# """Multi-round PoSH Investigation Framework using LangGraph, Ollama and Qdrant.

# Workflow:
#     Complainant intake
#         -> Respondent account and follow-up questions
#         -> Complainant reviews/responds to the respondent's account
#         -> Respondent may be asked to address new material points
#         -> Repeat as needed until the model recommends a factual summary

# There is no fixed turn limit. The LLM decides whether each party has provided
# sufficient information. Type 'quit' or 'exit' in the CLI to stop manually.

# Important: This tool creates a draft factual summary. It must not be used as an
# automated finding of guilt or as a substitute for an authorized human-led
# PoSH/Internal Committee process.
# """

# from __future__ import annotations

# import json
# import logging
# import re
# import difflib
# import sys
# from typing import Any, TypedDict

# from langchain_core.messages import SystemMessage
# from langchain_ollama import ChatOllama, OllamaEmbeddings
# from langgraph.graph import END, StateGraph
# from qdrant_client import QdrantClient

# # ---------------------------------------------------------------------------
# # LOGGING / CONSOLE
# # ---------------------------------------------------------------------------

# logging.basicConfig(
#     level=logging.INFO,
#     format="%(levelname)s: %(message)s",
# )
# logger = logging.getLogger("posh_investigation")

# if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
#     sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# # ---------------------------------------------------------------------------
# # CONFIGURATION
# # ---------------------------------------------------------------------------

# OLLAMA_BASE_URL = "http://localhost:11434"
# CHAT_MODEL = "artifish/llama3.2-uncensored:latest"
# EMBED_MODEL = "nomic-embed-text"

# QDRANT_HOST = "localhost"
# QDRANT_PORT = 6333
# QDRANT_COLLECTION = "sections"
# RETRIEVAL_LIMIT = 3

# # Phase values
# COMPLAINANT_INTAKE = "COMPLAINANT_INTAKE"
# RESPONDENT_INTAKE = "RESPONDENT_INTAKE"
# COMPLAINANT_CLARIFICATION = "COMPLAINANT_CLARIFICATION"
# RESPONDENT_FOLLOWUP = "RESPONDENT_FOLLOWUP"
# REPORTING = "REPORTING"

# llm = ChatOllama(
#     model=CHAT_MODEL,
#     base_url=OLLAMA_BASE_URL,
#     temperature=0.3,
# )

# llm_json = ChatOllama(
#     model=CHAT_MODEL,
#     base_url=OLLAMA_BASE_URL,
#     temperature=0,
#     format="json",
# )

# embeddings = OllamaEmbeddings(
#     model=EMBED_MODEL,
#     base_url=OLLAMA_BASE_URL,
# )

# qdrant = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)


# # ---------------------------------------------------------------------------
# # STATE
# # ---------------------------------------------------------------------------

# class InvestigationState(TypedDict):
#     phase: str
#     latest_input: str
#     agent_response: str

#     complainant_history: list[dict[str, str]]
#     respondent_history: list[dict[str, str]]

#     posh_context: str
#     extracted_facts: dict[str, Any]
#     missing_elements: list[str]
#     is_complainant_done: bool

#     contradictions: list[str]
#     is_respondent_done: bool

#     # Set to True when the complainant has actually replied to the respondent's
#     # account at least once. This stops the first review from skipping them.
#     has_complainant_reviewed_respondent: bool

#     # Output from the review node: ask_complainant, ask_respondent, or complete.
#     next_action: str
#     review_question: str
#     review_findings: list[str]

#     final_report: str


# # ---------------------------------------------------------------------------
# # HELPERS
# # ---------------------------------------------------------------------------

# def format_history(history: list[dict[str, str]]) -> str:
#     """Format one party's conversation history for the LLM."""
#     if not history:
#         return "No conversation recorded yet."

#     lines: list[str] = []
#     for message in history:
#         role = str(message.get("role", "unknown")).capitalize()
#         content = str(message.get("content", ""))
#         lines.append(f"{role}: {content}")
#     return "\n".join(lines)


# def invoke_text(prompt: str) -> str:
#     """Run the conversational model and return its text."""
#     response = llm.invoke([SystemMessage(content=prompt)])
#     content = response.content
#     if isinstance(content, str):
#         return content.strip()
#     return str(content).strip()


# def invoke_json(prompt: str) -> dict[str, Any]:
#     """Run the JSON model and parse a JSON object, tolerating code fences."""
#     response = llm_json.invoke([SystemMessage(content=prompt)])
#     content = response.content
#     raw = content if isinstance(content, str) else str(content)
#     raw = raw.strip()

#     # Some model versions return a JSON object inside markdown code fences.
#     raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
#     raw = re.sub(r"\s*```$", "", raw)

#     parsed = json.loads(raw)
#     if not isinstance(parsed, dict):
#         raise ValueError("The JSON model response was not an object.")
#     return parsed


# def normalize_string_list(value: Any) -> list[str]:
#     """Convert a model-generated list-like value to list[str]."""
#     if isinstance(value, list):
#         return [str(item).strip() for item in value if str(item).strip()]
#     if isinstance(value, str) and value.strip():
#         return [value.strip()]
#     return []


# def normalize_question(text: str) -> str:
#     """Normalize a question for duplicate detection."""
#     text = re.sub(r"[^a-z0-9\\s]", " ", text.lower())
#     return re.sub(r"\\s+", " ", text).strip()


# def previous_respondent_questions(history: list[dict[str, str]]) -> list[str]:
#     """Return questions previously shown to the respondent."""
#     questions = []
#     for item in history:
#         if item.get("role") != "assistant":
#             continue
#         content = str(item.get("content", "")).strip()
#         # Exclude the initial allegation/introduction unless it is phrased as a question.
#         if "?" in content:
#             questions.append(content)
#     return questions


# def is_duplicate_question(candidate: str, previous: list[str]) -> bool:
#     """Catch exact repeats and close paraphrases before displaying a question."""
#     candidate_norm = normalize_question(candidate)
#     if not candidate_norm:
#         return True

#     candidate_words = set(candidate_norm.split())
#     for old in previous:
#         old_norm = normalize_question(old)
#         if not old_norm:
#             continue
#         if candidate_norm == old_norm:
#             return True

#         similarity = difflib.SequenceMatcher(None, candidate_norm, old_norm).ratio()
#         old_words = set(old_norm.split())
#         overlap = len(candidate_words & old_words) / max(1, len(candidate_words | old_words))
#         if similarity >= 0.78 or overlap >= 0.72:
#             return True
#     return False


# def retrieve_posh_context(query: str) -> str:
#     """Retrieve relevant PoSH/legal document chunks from Qdrant.

#     Retrieval failure is surfaced in the terminal and is not disguised as a
#     successful retrieval. The conversation can continue, but the report prompt
#     instructs the model not to invent legal provisions.
#     """
#     try:
#         query_vector = embeddings.embed_query(query or "PoSH workplace complaint")
#         results = qdrant.query_points(
#             collection_name=QDRANT_COLLECTION,
#             query=query_vector,
#             limit=RETRIEVAL_LIMIT,
#             with_payload=True,
#         )

#         context_parts: list[str] = []
#         for point in results.points:
#             payload = point.payload or {}
#             heading = str(payload.get("heading", "")).strip()
#             text = str(payload.get("text", "")).strip()
#             if heading or text:
#                 context_parts.append(f"Title: {heading}\n{text}".strip())

#         if context_parts:
#             return "\n\n---\n\n".join(context_parts)
#         return "No matching legal context was found in the vector collection."

#     except Exception as exc:  # Qdrant may be unavailable during local development.
#         logger.warning("PoSH context retrieval failed: %s", exc)
#         return (
#             "LEGAL CONTEXT RETRIEVAL FAILED. Do not invent legal provisions or "
#             "claim that a statutory source was checked. Continue with neutral "
#             "fact gathering only."
#         )


# # ---------------------------------------------------------------------------
# # COMPLAINANT: INITIAL FACT EXTRACTION
# # ---------------------------------------------------------------------------

# def fact_extractor_node(state: InvestigationState) -> InvestigationState:
#     """Evaluate the complete complainant history for essential facts."""
#     history_str = format_history(state["complainant_history"])

#     # Search using the complete account where available, not only the final line.
#     retrieval_query = "\n".join(
#         msg["content"]
#         for msg in state["complainant_history"]
#         if msg.get("role") == "user"
#     )
#     context = retrieve_posh_context(retrieval_query or state["latest_input"])
#     state["posh_context"] = context
#     state["is_complainant_done"] = False

#     prompt = f"""
# You are an empathetic, careful PoSH complaint-intake fact extractor.
# Review the COMPLETE complainant conversation below. Do not evaluate whether
# an allegation is true or false.

# COMPLAINANT CONVERSATION:
# {history_str}

# RETRIEVED LEGAL CONTEXT (may be unavailable or incomplete):
# {context}

# Extract the available facts:
# - who was involved and their roles;
# - what conduct is being reported;
# - where it happened, if known;
# - when it happened, even approximately.

# DECISION RULES:
# - Set is_sufficient=true only when the core allegation is clear enough to
#   present neutrally to the respondent.
# - If the core conduct is still vague, set it to false and list the most
#   important details that need clarification.
# - Consider all earlier answers. Do not ask for details already supplied.
# - Do not insist on an exact date or details the complainant cannot remember.
# - Record unknown information as unknown. Never invent facts.
# - Ask only for details that are materially useful to understanding the account.
# - Ask least amount of questions opssible.

# Return ONLY a JSON object in this exact shape:
# {{
#   "facts": {{
#     "who": "...",
#     "what": "...",
#     "where": "...",
#     "when": "..."
#   }},
#   "missing_elements": [],
#   "is_sufficient": false
# }}
# """

#     try:
#         data = invoke_json(prompt)
#         facts = data.get("facts", {})
#         state["extracted_facts"] = facts if isinstance(facts, dict) else {}
#         state["missing_elements"] = normalize_string_list(
#             data.get("missing_elements", [])
#         )
#         state["is_complainant_done"] = data.get("is_sufficient") is True
#         state["posh_context"] = context
#     except Exception as exc:
#         logger.error("Fact extraction/JSON parsing failed: %s", exc)
#         state["is_complainant_done"] = False
#         if not state["missing_elements"]:
#             state["missing_elements"] = [
#                 "the specific conduct or incident being reported"
#             ]

#     return state


# def complainant_interviewer_node(state: InvestigationState) -> InvestigationState:
#     """Ask the complainant either an intake question or a review question."""
#     if state["phase"] == COMPLAINANT_CLARIFICATION:
#         # The review model has already formulated the next question for the
#         # complainant. Use it directly to avoid rewriting or losing its focus.
#         state["agent_response"] = (
#             state["review_question"].strip()
#             or "Having heard the respondent's account, is there anything important "
#                "you would like to clarify or add?"
#         )
#         state["review_question"] = ""
#         return state

#     missing = ", ".join(state["missing_elements"])
#     if not missing:
#         missing = "the most important detail still needed to understand the incident"

#     prompt = f"""
# You are an empathetic and objective PoSH intake assistant.

# Conversation so far:
# {format_history(state['complainant_history'])}

# Details requiring clarification:
# {missing}

# Ask exactly ONE respectful, specific follow-up question about the most
# important missing detail. Do not repeat questions already answered. Do not
# pressure the complainant to remember details they cannot recall. Do not make
# assumptions, give legal conclusions, or ask several questions at once.
# Return only the question.
# """
#     state["agent_response"] = invoke_text(prompt)
#     return state


# def transition_to_respondent_node(state: InvestigationState) -> InvestigationState:
#     """Prepare the neutral summary shown to the respondent."""
#     state["phase"] = RESPONDENT_INTAKE
#     state["is_respondent_done"] = False
#     state["review_question"] = ""

#     facts = json.dumps(state["extracted_facts"], indent=2, ensure_ascii=False)
#     prompt = f"""
# You are a neutral workplace investigation assistant.
# Prepare a brief, non-accusatory statement presenting the complaint to the
# respondent based ONLY on the facts below. Clearly describe these as reported
# allegations, not established facts. Do not invent names, dates, locations, or
# conduct. End by inviting the respondent to provide their account and correct
# any inaccuracies.

# Reported facts:
# {facts}

# Return only the statement to show the respondent.
# """
#     try:
#         state["agent_response"] = invoke_text(prompt)
#     except Exception as exc:
#         logger.error("Could not generate respondent introduction: %s", exc)
#         state["agent_response"] = (
#             "The complainant has described a workplace incident. These are "
#             "allegations, not findings. Please provide your account of the "
#             "events and clarify any details you believe are inaccurate."
#         )
#     return state


# # ---------------------------------------------------------------------------
# # RESPONDENT: ACCOUNT AND FOLLOW-UP ANALYSIS
# # ---------------------------------------------------------------------------

# def respondent_analyzer_node(state: InvestigationState) -> InvestigationState:
#     """Check whether the respondent has addressed the material allegations."""
#     facts = json.dumps(state["extracted_facts"], indent=2, ensure_ascii=False)
#     complainant_history = format_history(state["complainant_history"])
#     respondent_history = format_history(state["respondent_history"])

#     state["is_respondent_done"] = False

#     prompt = f"""
# You are an objective PoSH investigation assistant. Assess whether the
# respondent has had a fair opportunity to address the material allegations and
# has given a sufficiently clear account of their position.

# REPORTED COMPLAINT FACTS:
# {facts}

# COMPLAINANT HISTORY:
# {complainant_history}

# RESPONDENT HISTORY (includes prompts and answers):
# {respondent_history}

# Identify direct inconsistencies between accounts and important allegations
# that the respondent has not yet addressed.

# DECISION RULES:
# - is_done=true when the respondent has meaningfully addressed the main
#   allegations and their position is sufficiently clear to return to the
#   complainant for review.
# - A clear denial can count as an answer; do not require an admission.
# - A disagreement or contradiction does NOT by itself mean the respondent has
#   failed to answer. The complainant may need to be asked about it next.
# - is_done=false when a material allegation or ambiguity still needs a fair,
#   targeted follow-up question for the respondent.
# - Do not assume either party is truthful or untruthful.
# - Do not invent contradictions. Consider the respondent's complete history.
# - Do not repeat questions
# - Ask least amount of questions opssible.


# Return ONLY JSON:
# {{
#   "contradictions": [],
#   "unanswered_points": [],
#   "is_done": false
# }}
# """

#     try:
#         data = invoke_json(prompt)
#         state["contradictions"] = normalize_string_list(
#             data.get("contradictions", [])
#         )
#         unanswered = normalize_string_list(data.get("unanswered_points", []))
#         state["is_respondent_done"] = data.get("is_done") is True

#         # Save unresolved points alongside contradictions for the review model.
#         state["review_findings"] = list(dict.fromkeys(
#             state["contradictions"] + unanswered
#         ))

#         if state["is_respondent_done"]:
#             state["phase"] = COMPLAINANT_CLARIFICATION

#     except Exception as exc:
#         logger.error("Respondent analysis/JSON parsing failed: %s", exc)
#         state["is_respondent_done"] = False
#         if not state["review_findings"]:
#             state["review_findings"] = [
#                 "The respondent's answer could not be evaluated; ask a neutral follow-up."
#             ]

#     return state


# def respondent_interviewer_node(state: InvestigationState) -> InvestigationState:
#     """Ask one respondent question and block repeats before showing them."""
#     previous = previous_respondent_questions(state["respondent_history"])

#     # Prefer the cross-party review question, but never display it if it repeats
#     # something already asked. If it repeats, ask the model for a different,
#     # material question instead.
#     review_candidate = ""
#     if state["phase"] == RESPONDENT_FOLLOWUP and state["review_question"].strip():
#         review_candidate = state["review_question"].strip()
#         state["review_question"] = ""

#     if review_candidate and not is_duplicate_question(review_candidate, previous):
#         state["agent_response"] = review_candidate
#         return state

#     facts = json.dumps(state["extracted_facts"], indent=2, ensure_ascii=False)
#     contradictions = "\\n".join(state["contradictions"]) or "None identified so far."
#     respondent_history = format_history(state["respondent_history"])
#     banned_questions = "\\n".join(f"- {q}" for q in previous) or "None yet."

#     base_prompt = f"""
# You are an objective, professional PoSH investigation assistant.

# REPORTED COMPLAINT FACTS:
# {facts}

# COMPLETE RESPONDENT CONVERSATION (includes prior questions and answers):
# {respondent_history}

# INCONSISTENCIES IDENTIFIED:
# {contradictions}

# QUESTIONS ALREADY ASKED — DO NOT REPEAT OR PARAPHRASE THESE:
# {banned_questions}

# Ask exactly ONE neutral, non-accusatory question about the most important
# material allegation, ambiguity, or inconsistency that the respondent has NOT
# adequately addressed. Read the respondent's answers and do not treat a clear
# denial as unanswered merely because it is a denial. Do not seek an admission
# of wrongdoing. The new question must address a different, specific point from
# all previously asked questions. If no material unanswered point remains, return
# the exact token: NO_FURTHER_UNIQUE_QUESTION

# Return only the question or NO_FURTHER_UNIQUE_QUESTION.
# """

#     candidate = ""
#     for attempt in range(3):
#         prompt = base_prompt
#         if attempt:
#             prompt += f"""

# Your previous proposed question was repetitive or unusable:
# {candidate}

# Generate a genuinely different question about a distinct material point, or
# return NO_FURTHER_UNIQUE_QUESTION. Do not merely reword the same question.
# """
#         try:
#             candidate = invoke_text(prompt).strip().strip('"')
#         except Exception as exc:
#             logger.warning("Respondent question generation failed: %s", exc)
#             candidate = ""

#         if candidate and candidate.upper() != "NO_FURTHER_UNIQUE_QUESTION":
#             if not is_duplicate_question(candidate, previous):
#                 state["agent_response"] = candidate
#                 return state

#     # Do not trap the respondent in a loop when the model cannot identify a
#     # genuinely new question. Return to complainant review so the workflow can
#     # assess the accounts rather than repeating a question indefinitely.
#     state["phase"] = COMPLAINANT_CLARIFICATION
#     state["next_action"] = "ask_complainant"
#     state["review_question"] = (
#         "The respondent has provided their account. Is there a specific "
#         "statement or material point in that account you would like to clarify?"
#     )
#     state["agent_response"] = state["review_question"]
#     return state


# # ---------------------------------------------------------------------------
# # CROSS-PARTY REVIEW / ALTERNATING CLARIFICATION
# # ---------------------------------------------------------------------------

# def complainant_review_node(state: InvestigationState) -> InvestigationState:
#     """Compare both accounts and decide who, if anyone, needs another turn."""
#     facts = json.dumps(state["extracted_facts"], indent=2, ensure_ascii=False)
#     complainant_history = format_history(state["complainant_history"])
#     respondent_history = format_history(state["respondent_history"])
#     findings = "\n".join(state["review_findings"] or state["contradictions"])
#     if not findings:
#         findings = "No specific contradiction has been recorded yet."

#     has_reviewed = state["has_complainant_reviewed_respondent"]
#     if has_reviewed:
#         review_status = (
#             "The complainant has already had at least one chance to respond to "
#             "the respondent's account. Review their latest answer as well as "
#             "all previous turns."
#         )
#     else:
#         review_status = (
#             "This is the first review of the respondent's account by the "
#             "complainant. If there is a material disagreement, unexplained "
#             "denial, or important new factual claim, ask the complainant to "
#             "clarify it before deciding whether the respondent needs another turn. "
#             "Do NOT send the matter straight back to the respondent on this first review."
#         )

#     prompt = f"""
# You coordinate a neutral, multi-round PoSH fact-gathering process. Read BOTH
# parties' complete histories and select the most appropriate next action.
# Do not determine guilt or decide whose account is true.

# REPORTED FACTS:
# {facts}

# COMPLAINANT HISTORY:
# {complainant_history}

# RESPONDENT HISTORY:
# {respondent_history}

# CURRENT REVIEW FINDINGS:
# {findings}

# REVIEW STATUS:
# {review_status}

# Choose exactly one next_action:
# 1. "ask_complainant": Ask the complainant one clear question about a material
#    discrepancy, denial, new fact, ambiguity, or unanswered point in the
#    respondent's account. Also choose this if the complainant's own response
#    to a prior clarification question was incomplete or unclear.
# 2. "ask_respondent": Use this only after the complainant has had a chance to
#    respond. The complainant's latest response must raise a material new point,
#    challenge, or clarification that the respondent should be given an
#    opportunity to address. The question must be directed to the respondent.
# 3. "complete": Use this when both parties have had a reasonable opportunity
#    to address the material points and there are no further material questions
#    worth asking. The parties do not need to agree for questioning to end.

# Avoid repetitive questioning. Do not continue merely because minor details
# could be explored forever. Ask only about material facts. When choosing
# "ask_complainant" or "ask_respondent", provide exactly one targeted question
# in the "question" field. For "complete", question can be an empty string.

# Return ONLY JSON:
# {{
#   "next_action": "ask_complainant",
#   "question": "...",
#   "review_findings": []
# }}
# """

#     try:
#         data = invoke_json(prompt)
#         action = str(data.get("next_action", "ask_complainant")).strip().lower()
#         question = str(data.get("question", "")).strip()
#         state["review_findings"] = normalize_string_list(
#             data.get("review_findings", state["review_findings"])
#         )

#         if action not in {"ask_complainant", "ask_respondent", "complete"}:
#             action = "ask_complainant"

#         # The first post-respondent review must give the complainant a chance
#         # to comment before sending any new issue back to the respondent.
#         if not has_reviewed and action == "ask_respondent":
#             action = "ask_complainant"
#             question = "The respondent has provided their account. What, if anything, would you like to clarify or add about their explanation?"

#         if action in {"ask_complainant", "ask_respondent"} and not question:
#             if action == "ask_complainant":
#                 question = (
#                     "Having heard the respondent's account, is there anything "
#                     "important you would like to clarify or add?"
#                 )
#             else:
#                 question = (
#                     "The complainant has raised a further point. Please explain "
#                     "your account of that point and provide any relevant context."
#                 )

#         state["next_action"] = action
#         state["review_question"] = question

#         if action == "ask_complainant":
#             state["phase"] = COMPLAINANT_CLARIFICATION
#             state["agent_response"] = question
#         elif action == "ask_respondent":
#             state["phase"] = RESPONDENT_FOLLOWUP
#             state["is_respondent_done"] = False
#             state["agent_response"] = question
#         else:
#             state["next_action"] = "complete"

#     except Exception as exc:
#         logger.error("Cross-party review/JSON parsing failed: %s", exc)
#         # When review fails, avoid silently claiming that the case is complete.
#         # Invite one neutral clarification and allow the model to review again.
#         question = (
#             "Having heard the respondent's account, is there anything important "
#             "you would like to clarify or add?"
#         )
#         state["next_action"] = "ask_complainant"
#         state["review_question"] = question
#         state["phase"] = COMPLAINANT_CLARIFICATION
#         state["agent_response"] = question

#     return state


# def cross_party_router(state: InvestigationState) -> str:
#     action = state.get("next_action", "ask_complainant")
#     if action == "ask_respondent":
#         return "respondent_interviewer"
#     if action == "complete":
#         return "report_generator"
#     return "complainant_interviewer"


# def respondent_router(state: InvestigationState) -> str:
#     """Continue respondent questions until the LLM says their account is clear."""
#     if state["is_respondent_done"]:
#         return "complainant_review"
#     return "respondent_interviewer"


# def complainant_router(state: InvestigationState) -> str:
#     """Continue initial complainant questions until core facts are sufficient."""
#     if state["is_complainant_done"]:
#         return "transition_to_respondent"
#     return "complainant_interviewer"


# def dispatch_router(state: InvestigationState) -> str:
#     """Choose the correct workflow based on the current phase."""
#     phase = state["phase"]
#     if phase == COMPLAINANT_INTAKE:
#         return "fact_extractor"
#     if phase in {RESPONDENT_INTAKE, RESPONDENT_FOLLOWUP}:
#         return "respondent_analyzer"
#     if phase == COMPLAINANT_CLARIFICATION:
#         return "complainant_review"
#     return "report_generator"


# # ---------------------------------------------------------------------------
# # FINAL FACTUAL REPORT
# # ---------------------------------------------------------------------------

# def report_generator_node(state: InvestigationState) -> InvestigationState:
#     """Create a neutral factual summary for authorized human review."""
#     state["phase"] = REPORTING

#     facts = json.dumps(state["extracted_facts"], indent=2, ensure_ascii=False)
#     complainant_history = format_history(state["complainant_history"])
#     respondent_history = format_history(state["respondent_history"])
#     findings = "\n".join(state["review_findings"] or state["contradictions"])

#     prompt = f"""
# You are preparing a DRAFT factual summary for an authorized human reviewer in
# an internal workplace complaint process. You are not the decision-maker.

# Extracted initial facts:
# {facts}

# Full complainant history:
# {complainant_history}

# Full respondent history:
# {respondent_history}

# Recorded discrepancies / points for review:
# {findings or 'No specific discrepancies were recorded.'}

# Write a clear report with these headings:
# 1. Purpose and scope
# 2. Summary of the complainant's account
# 3. Summary of the respondent's account
# 4. Timeline, only to the extent supported by the accounts
# 5. Areas of agreement
# 6. Disputed or inconsistent points
# 7. Clarifications obtained from each party
# 8. Information still missing or not independently verified
# 9. Limitations and human-review note

# Requirements:
# - Use neutral language and attribute statements to the speaker.
# - Clearly distinguish allegations, denials, agreed details, and verified facts.
# - Do not invent evidence, findings, quotations, dates, or legal provisions.
# - Do not infer guilt, credibility, or legal liability from these conversations.
# - If legal context retrieval failed, do not cite or fabricate legal rules.
# - State that this is a draft summary and all findings require review by the
#   appropriate authorized human/committee.
# """

#     try:
#         state["final_report"] = invoke_text(prompt)
#     except Exception as exc:
#         logger.error("Report generation failed: %s", exc)
#         state["final_report"] = (
#             "Draft factual summary could not be generated because the language "
#             "model failed. Please preserve the conversation histories below and "
#             "have an authorized reviewer prepare the summary.\n\n"
#             "COMPLAINANT HISTORY\n"
#             + complainant_history
#             + "\n\nRESPONDENT HISTORY\n"
#             + respondent_history
#         )

#     state["agent_response"] = (
#         "Investigation questioning is complete. The following is a draft "
#         "factual summary for authorized human review; it is not a finding "
#         "of guilt or legal liability.\n\n"
#         + state["final_report"]
#     )
#     return state


# # ---------------------------------------------------------------------------
# # BUILD LANGGRAPH
# # ---------------------------------------------------------------------------

# def build_investigation_graph():
#     workflow = StateGraph(InvestigationState)

#     workflow.add_node("dispatch", lambda state: state)
#     workflow.add_node("fact_extractor", fact_extractor_node)
#     workflow.add_node("complainant_interviewer", complainant_interviewer_node)
#     workflow.add_node("transition_to_respondent", transition_to_respondent_node)
#     workflow.add_node("respondent_analyzer", respondent_analyzer_node)
#     workflow.add_node("respondent_interviewer", respondent_interviewer_node)
#     workflow.add_node("complainant_review", complainant_review_node)
#     workflow.add_node("report_generator", report_generator_node)

#     workflow.set_entry_point("dispatch")

#     workflow.add_conditional_edges(
#         "dispatch",
#         dispatch_router,
#         {
#             "fact_extractor": "fact_extractor",
#             "respondent_analyzer": "respondent_analyzer",
#             "complainant_review": "complainant_review",
#             "report_generator": "report_generator",
#         },
#     )

#     workflow.add_conditional_edges(
#         "fact_extractor",
#         complainant_router,
#         {
#             "complainant_interviewer": "complainant_interviewer",
#             "transition_to_respondent": "transition_to_respondent",
#         },
#     )
#     workflow.add_edge("complainant_interviewer", END)
#     workflow.add_edge("transition_to_respondent", END)

#     workflow.add_conditional_edges(
#         "respondent_analyzer",
#         respondent_router,
#         {
#             "respondent_interviewer": "respondent_interviewer",
#             "complainant_review": "complainant_review",
#         },
#     )
#     workflow.add_edge("respondent_interviewer", END)

#     workflow.add_conditional_edges(
#         "complainant_review",
#         cross_party_router,
#         {
#             "complainant_interviewer": "complainant_interviewer",
#             "respondent_interviewer": "respondent_interviewer",
#             "report_generator": "report_generator",
#         },
#     )

#     workflow.add_edge("report_generator", END)
#     return workflow.compile()


# # ---------------------------------------------------------------------------
# # INTERACTIVE CLI
# # ---------------------------------------------------------------------------

# def initial_state() -> InvestigationState:
#     return {
#         "phase": COMPLAINANT_INTAKE,
#         "latest_input": "",
#         "agent_response": (
#             "Hello. I am the PoSH complaint-intake assistant. Please describe "
#             "the incident in your own words. Include who was involved, what "
#             "happened, where it happened, and when, to the extent you know."
#         ),
#         "complainant_history": [],
#         "respondent_history": [],
#         "posh_context": "",
#         "extracted_facts": {},
#         "missing_elements": [],
#         "is_complainant_done": False,
#         "contradictions": [],
#         "is_respondent_done": False,
#         "has_complainant_reviewed_respondent": False,
#         "next_action": "",
#         "review_question": "",
#         "review_findings": [],
#         "final_report": "",
#     }


# def main() -> None:
#     graph = build_investigation_graph()
#     state = initial_state()

#     print("=" * 68)
#     print("PoSH Multi-Round Investigation Framework")
#     print("Questioning continues until the model recommends completion.")
#     print("Type 'quit' or 'exit' at any time to stop.")
#     print("=" * 68)
#     print(f"\n[Agent]: {state['agent_response']}")

#     while state["phase"] != REPORTING:
#         active_phase = state["phase"]

#         if active_phase in {COMPLAINANT_INTAKE, COMPLAINANT_CLARIFICATION}:
#             prompt_label = "Complainant"
#         else:
#             prompt_label = "Respondent"

#         try:
#             user_input = input(f"\n[{prompt_label}]: ").strip()
#         except (EOFError, KeyboardInterrupt):
#             print("\nSession terminated by user.")
#             break

#         if user_input.lower() in {"quit", "exit"}:
#             print("Session terminated.")
#             break
#         if not user_input:
#             continue

#         state["latest_input"] = user_input

#         # Record the user's message against the party who was asked to answer.
#         if active_phase in {COMPLAINANT_INTAKE, COMPLAINANT_CLARIFICATION}:
#             state["complainant_history"].append({
#                 "role": "user",
#                 "content": user_input,
#             })
#             if active_phase == COMPLAINANT_CLARIFICATION:
#                 state["has_complainant_reviewed_respondent"] = True
#         else:
#             state["respondent_history"].append({
#                 "role": "user",
#                 "content": user_input,
#             })

#         # The dispatch node starts the correct phase on every invocation.
#         try:
#             state = graph.invoke(state)
#         except Exception as exc:
#             logger.exception("Investigation graph failed: %s", exc)
#             print(
#                 "\n[System Error] The investigation step failed. Check that "
#                 "Ollama is running, the configured models are installed, "
#                 "Qdrant is available if needed, and all packages are installed."
#             )
#             print("You can type 'exit' to stop the session.")
#             continue

#         if state["phase"] == REPORTING:
#             print("\n" + "=" * 68)
#             print("INVESTIGATION QUESTIONING COMPLETE")
#             print("=" * 68)
#             print(f"\n[System]:\n{state['agent_response']}")
#             break

#         # Assign the agent's generated question/statement to the correct party.
#         if state["phase"] in {COMPLAINANT_INTAKE, COMPLAINANT_CLARIFICATION}:
#             state["complainant_history"].append({
#                 "role": "assistant",
#                 "content": state["agent_response"],
#             })
#             print(f"\n[Agent -> Complainant]: {state['agent_response']}")
#         else:
#             state["respondent_history"].append({
#                 "role": "assistant",
#                 "content": state["agent_response"],
#             })
#             print(f"\n[Agent -> Respondent]: {state['agent_response']}")


# if __name__ == "__main__":
#     main()
























"""Two-statement PoSH fact-summary tool using Ollama and Qdrant.

Workflow:
    1. Ask the complainant for one complete account.
    2. Show that account to the respondent and ask for one complete response.
    3. Generate a detailed, neutral draft summary and a confidence score.

There are no AI-generated follow-up questions or additional interview rounds.

The confidence score measures the completeness and clarity of the draft summary
based on the two statements. It does NOT measure whether either person is
truthful, whether an allegation is proven, or whether misconduct occurred.

This tool is an aid for an authorized human reviewer. It is not an automated
finding of guilt or a substitute for an authorized PoSH/Internal Committee process.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from typing import Any

from langchain_core.messages import SystemMessage
from langchain_ollama import ChatOllama, OllamaEmbeddings
from qdrant_client import QdrantClient


# ---------------------------------------------------------------------------
# LOGGING / CONSOLE
# ---------------------------------------------------------------------------

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("posh_two_statement_summary")

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

OLLAMA_BASE_URL = "http://localhost:11434"
CHAT_MODEL = "artifish/llama3.2-uncensored:latest"
EMBED_MODEL = "nomic-embed-text"

QDRANT_HOST = "localhost"
QDRANT_PORT = 6333
QDRANT_COLLECTION = "sections"
RETRIEVAL_LIMIT = 3

llm = ChatOllama(
    model=CHAT_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=0.2,
)

llm_json = ChatOllama(
    model=CHAT_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=0,
    format="json",
)

embeddings = OllamaEmbeddings(
    model=EMBED_MODEL,
    base_url=OLLAMA_BASE_URL,
)

qdrant = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)


# ---------------------------------------------------------------------------
# INPUT HELPERS
# ---------------------------------------------------------------------------

def read_statement(prompt: str) -> str:
    """Read a complete multi-line statement until the user enters /done."""
    print(prompt)
    print("(You may enter multiple lines. Type /done on a new line when finished.)")

    lines: list[str] = []
    while True:
        try:
            line = input()
        except (EOFError, KeyboardInterrupt):
            print("\nInput ended.")
            break

        if line.strip().lower() == "/done":
            break
        lines.append(line)

    return "\n".join(lines).strip()


def format_statement(text: str) -> str:
    return text.strip() if text.strip() else "No statement was provided."


# ---------------------------------------------------------------------------
# OPTIONAL PoSH REFERENCE RETRIEVAL
# ---------------------------------------------------------------------------

def retrieve_posh_context(query: str) -> str:
    """Retrieve potentially relevant PoSH reference chunks; fail gracefully."""
    try:
        query_vector = embeddings.embed_query(query or "PoSH workplace complaint")
        results = qdrant.query_points(
            collection_name=QDRANT_COLLECTION,
            query=query_vector,
            limit=RETRIEVAL_LIMIT,
            with_payload=True,
        )

        context_parts: list[str] = []
        for point in results.points:
            payload = point.payload or {}
            heading = str(payload.get("heading", "")).strip()
            content = str(payload.get("text", "")).strip()
            if heading or content:
                context_parts.append(f"Title: {heading}\n{content}".strip())

        if context_parts:
            return "\n\n---\n\n".join(context_parts)

        return "No matching PoSH reference material was found in Qdrant."

    except Exception as exc:
        logger.warning("PoSH reference retrieval unavailable: %s", exc)
        return "PoSH reference retrieval was unavailable. Do not invent legal provisions."


# ---------------------------------------------------------------------------
# REPORT GENERATION
# ---------------------------------------------------------------------------

CONFIDENCE_DIMENSIONS = {
    "completeness": 30,
    "specificity": 25,
    "clarity": 20,
    "cross_account_comparability": 15,
    "attribution": 10,
}


def _to_text(value: Any, default: str = "Not provided.") -> str:
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip() or default
    return str(value)


def _to_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _clamp_score(value: Any, maximum: int) -> int:
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        score = 0
    return max(0, min(maximum, score))


def confidence_label(score: int) -> str:
    if score < 40:
        return "Low"
    if score < 70:
        return "Moderate"
    return "High"


def build_report_prompt(
    complainant_statement: str,
    respondent_statement: str,
    posh_context: str,
) -> str:
    return f"""
You are an impartial workplace fact-summary assistant supporting an authorized
PoSH/Internal Committee reviewer. You are NOT an investigator, judge, or
credibility assessor. You must not decide whether either person is telling the
truth or whether misconduct occurred.

COMPLAINANT'S COMPLETE STATEMENT:
{complainant_statement}

RESPONDENT'S COMPLETE STATEMENT:
{respondent_statement}

OPTIONAL RETRIEVED PoSH REFERENCE CONTEXT:
{posh_context}

TASK:
Prepare a detailed, neutral draft factual summary using only the two statements.
The retrieved reference context may be used only for a brief reference note; it
must not be used to invent facts or make a legal finding. Attribute disputed
claims to the person who made them. Distinguish clearly between reported claims,
denials, points both accounts agree on, and matters that remain unknown.

Do not ask any questions. Do not create follow-up interview questions. Do not
infer motive, credibility, guilt, legal liability, or whether an allegation is
proven. Do not describe an allegation as a verified fact unless the statements
actually establish that both parties agree on it; even then call it an agreed
account rather than independently verified evidence. Do not invent dates,
locations, witnesses, documents, quotations, or statutory provisions.

Return ONLY one valid JSON object with this exact structure:
{{
  "purpose_and_scope": "...",
  "executive_summary": "...",
  "complainant_account": "...",
  "respondent_account": "...",
  "incident_timeline": ["..."],
  "areas_of_agreement": ["..."],
  "disputed_or_inconsistent_points": ["..."],
  "information_not_provided_or_not_verified": ["..."],
  "evidence_or_records_mentioned": ["..."],
  "human_review_notes": ["..."],
  "reference_context_note": "...",
  "confidence_assessment": {{
    "completeness": {{"score": 0, "reason": "..."}},
    "specificity": {{"score": 0, "reason": "..."}},
    "clarity": {{"score": 0, "reason": "..."}},
    "cross_account_comparability": {{"score": 0, "reason": "..."}},
    "attribution": {{"score": 0, "reason": "..."}},
    "overall_rationale": "..."
  }}
}}

CONFIDENCE SCORE RUBRIC (score the quality of the SUMMARY, not truthfulness):
- completeness: 0 to 30. How much relevant incident information is present?
- specificity: 0 to 25. Are actions, people, timing, and context described
  specifically enough to summarize without guessing?
- clarity: 0 to 20. Are the accounts understandable and sufficiently coherent?
- cross_account_comparability: 0 to 15. Can the two accounts be meaningfully
  compared on the same incident and material points?
- attribution: 0 to 10. Can claims, denials, agreements, and uncertainties be
  clearly attributed to the relevant speaker?

Use only whole-number scores within each dimension's stated range. The software
will add the five dimension scores to produce the final score out of 100.
A contradiction does not automatically lower the score; clearly identifying a
disagreement can still make the summary useful. Missing information should be
identified rather than guessed. This is a heuristic, not a statistically
calibrated probability and not a measure of credibility or guilt.
"""


def invoke_report(prompt: str) -> dict[str, Any]:
    response = llm_json.invoke([SystemMessage(content=prompt)])
    content = response.content
    raw = content if isinstance(content, str) else str(content)
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)

    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("The model did not return a JSON object.")
    return parsed


def format_report(data: dict[str, Any]) -> str:
    sections = [
        ("1. PURPOSE AND SCOPE", _to_text(data.get("purpose_and_scope"))),
        ("2. EXECUTIVE SUMMARY", _to_text(data.get("executive_summary"))),
        ("3. COMPLAINANT'S ACCOUNT", _to_text(data.get("complainant_account"))),
        ("4. RESPONDENT'S ACCOUNT", _to_text(data.get("respondent_account"))),
    ]

    output: list[str] = []
    for heading, body in sections:
        output.extend([heading, "-" * len(heading), body, ""])

    list_sections = [
        ("5. INCIDENT TIMELINE", "incident_timeline"),
        ("6. AREAS OF AGREEMENT", "areas_of_agreement"),
        ("7. DISPUTED OR INCONSISTENT POINTS", "disputed_or_inconsistent_points"),
        ("8. INFORMATION NOT PROVIDED OR NOT INDEPENDENTLY VERIFIED", "information_not_provided_or_not_verified"),
        ("9. EVIDENCE OR RECORDS MENTIONED", "evidence_or_records_mentioned"),
        ("10. NOTES FOR AUTHORIZED HUMAN REVIEW", "human_review_notes"),
    ]

    for heading, key in list_sections:
        output.extend([heading, "-" * len(heading)])
        items = _to_list(data.get(key))
        if items:
            output.extend(f"- {item}" for item in items)
        else:
            output.append("- None identified from the statements provided.")
        output.append("")

    output.extend([
        "11. RETRIEVED REFERENCE CONTEXT",
        "-------------------------------",
        _to_text(data.get("reference_context_note"), "No reference-context note provided."),
        "",
    ])

    assessment = data.get("confidence_assessment")
    if not isinstance(assessment, dict):
        assessment = {}

    scores: dict[str, int] = {}
    reasons: dict[str, str] = {}
    for dimension, maximum in CONFIDENCE_DIMENSIONS.items():
        item = assessment.get(dimension, {})
        if not isinstance(item, dict):
            item = {}
        scores[dimension] = _clamp_score(item.get("score", 0), maximum)
        reasons[dimension] = _to_text(item.get("reason"), "No rationale provided.")

    total_score = sum(scores.values())
    label = confidence_label(total_score)

    output.extend([
        "12. CONFIDENCE SCORE",
        "--------------------",
        "Score breakdown:",
        f"- Completeness: {scores['completeness']}/30 — {reasons['completeness']}",
        f"- Specificity: {scores['specificity']}/25 — {reasons['specificity']}",
        f"- Clarity: {scores['clarity']}/20 — {reasons['clarity']}",
        f"- Cross-account comparability: {scores['cross_account_comparability']}/15 — {reasons['cross_account_comparability']}",
        f"- Attribution: {scores['attribution']}/10 — {reasons['attribution']}",
        "",
        "Overall rationale: " + _to_text(assessment.get("overall_rationale")),
        "",
        "IMPORTANT: This heuristic score reflects only how complete, clear, and comparable the two submitted statements are for preparing this summary. It is NOT a probability that an allegation is true, a credibility score for either person, or a finding of guilt/legal liability. The accounts have not been independently verified. An authorized human/committee must review the full matter and any supporting evidence before reaching findings.",
        "",
        f"FINAL SUMMARY CONFIDENCE SCORE: {total_score}/100 ({label}) — summary quality only, not truthfulness or credibility.",
    ])

    return "\n".join(output)


def fallback_report(complainant_statement: str, respondent_statement: str, error: Exception) -> str:
    """Preserve both statements if the model is unavailable or returns invalid JSON."""
    return f"""DETAILED SUMMARY GENERATION FAILED
==================================
The language model could not generate the structured summary: {error}

COMPLAINANT'S STATEMENT
-----------------------
{format_statement(complainant_statement)}

RESPONDENT'S STATEMENT
----------------------
{format_statement(respondent_statement)}

The score could not be calculated because structured model output was unavailable.
Do not interpret this as a zero score or as an assessment of either person's credibility.
An authorized human reviewer should prepare and assess the summary.

FINAL SUMMARY CONFIDENCE SCORE: Not available
"""


# ---------------------------------------------------------------------------
# MAIN: EXACTLY TWO STATEMENT PROMPTS, THEN REPORT
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 72)
    print("PoSH TWO-STATEMENT FACT SUMMARY")
    print("This tool asks for one statement from each party, then creates a report.")
    print("No follow-up questions or additional interview rounds will be asked.")
    print("=" * 72)

    complainant_statement = read_statement(
        "\nQUESTION 1 — COMPLAINANT\n"
        "Please provide your complete account of the incident. Include who was involved, "
        "what happened, when and where it happened (if known), any relevant context, "
        "and any witnesses or records you believe may be relevant."
    )

    print("\n" + "=" * 72)
    print("COMPLAINANT STATEMENT RECORDED")
    print("=" * 72)

    respondent_prompt = (
        "\nQUESTION 2 — RESPONDENT\n"
        "The complainant's statement is shown below. Please provide your complete "
        "response. Explain what you agree or disagree with, provide your own account "
        "and relevant context, and mention any witnesses or records you believe may "
        "be relevant. A denial or disagreement is acceptable; you are not expected "
        "to agree with the complaint.\n\n"
        "COMPLAINANT'S STATEMENT\n"
        "-----------------------\n"
        f"{format_statement(complainant_statement)}"
    )
    respondent_statement = read_statement(respondent_prompt)

    print("\nBoth statements have been recorded. Generating the detailed summary...")

    combined_text = (
        "COMPLAINANT STATEMENT:\n"
        + format_statement(complainant_statement)
        + "\n\nRESPONDENT STATEMENT:\n"
        + format_statement(respondent_statement)
    )
    posh_context = retrieve_posh_context(combined_text)
    prompt = build_report_prompt(
        format_statement(complainant_statement),
        format_statement(respondent_statement),
        posh_context,
    )

    try:
        report_data = invoke_report(prompt)
        final_report = format_report(report_data)
    except Exception as exc:
        logger.exception("Report generation failed")
        final_report = fallback_report(
            complainant_statement,
            respondent_statement,
            exc,
        )

    print("\n" + "=" * 72)
    print("DETAILED FACTUAL SUMMARY")
    print("=" * 72)
    print(final_report)

    # Save a copy so the report is not lost when the terminal closes.
    try:
        with open("posh_investigation_summary.txt", "w", encoding="utf-8") as file:
            file.write(final_report)
        print("\nReport saved to: posh_investigation_summary.txt")
    except OSError as exc:
        logger.warning("Could not save report: %s", exc)


if __name__ == "__main__":
    main()
