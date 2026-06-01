import streamlit as st
from duckduckgo_search import DDGS

# ── Persistent State ─────────────────────────────────────────────────────────

if "memory" not in st.session_state:
    st.session_state.memory = [
        {"score": 60, "decision": "pursue", "outcome": "failure"},
        {"score": 65, "decision": "pursue", "outcome": "failure"},
        {"score": 62, "decision": "pursue", "outcome": "failure"},
        {"score": 90, "decision": "pursue", "outcome": "success"},
        {"score": 80, "decision": "pursue", "outcome": "success"},
    ]

if "threshold" not in st.session_state:
    st.session_state.threshold = 70

# ── Agents ───────────────────────────────────────────────────────────────────

def learn_from_memory(memory, threshold):
    low_score_failures = [m for m in memory if m["score"] < 70 and m["outcome"] == "failure"]
    if len(low_score_failures) >= 3:
        threshold += 5
    return threshold


def research_agent(lead):
    summary = f"{lead['name']} is requesting: {lead['request']} with a budget of {lead['budget']}."
    external_context = ""
    try:
        results = DDGS().text(lead["name"], max_results=3)
        snippets = [r["body"] for r in results if "body" in r]
        external_context = " | ".join(snippets)
    except Exception as e:
        external_context = f"Search unavailable: {str(e)}"
    return {
        "name": lead["name"],
        "budget": lead["budget"],
        "request": lead["request"],
        "summary": summary,
        "external_context": external_context
    }


def analysis_agent(research):
    budget = research["budget"]
    request = research["request"].lower()

    raw_context = research["external_context"][:300]
    context = " ".join(raw_context.lower().split())

    budget_score = 60 if budget >= 10000 else 20
    request_score = 40 if any(k in request for k in ["ai", "automation", "chatbot"]) else 10

    positive_keywords = ["ai", "technology", "software", "startup"]
    negative_keywords = ["scam", "fraud", "lawsuit"]

    positive_matches = sum(1 for k in positive_keywords if k in context)
    negative_matches = sum(1 for k in negative_keywords if k in context)

    if negative_matches >= 2:
        context_score = -20
        context_reason = f"Too many red flags ({negative_matches} negative matches)."
    elif positive_matches >= 2:
        context_score = 10
        context_reason = f"Strong positive signals ({positive_matches} positive matches)."
    else:
        context_score = 0
        context_reason = f"Insufficient signals (positive: {positive_matches}, negative: {negative_matches})."

    total_score = budget_score + request_score + context_score
    strength = "strong" if total_score >= 70 else "moderate" if total_score >= 50 else "weak"

    analysis_reason = (
        f"Budget score: {budget_score}, Request score: {request_score}, "
        f"Context score: {context_score} ({context_reason}), Total: {total_score}."
    )
    return {
        "strength": strength,
        "score": total_score,
        "analysis_reason": analysis_reason,
        "budget_score": budget_score,
        "request_score": request_score,
        "context_score": context_score
    }


def strategy_agent(analysis, threshold):
    decision = "pursue" if analysis["score"] >= threshold else "ignore"

    budget_label = "High budget" if analysis["budget_score"] >= 60 else "Low budget"
    request_label = "High-value request (AI/automation/chatbot)" if analysis["request_score"] >= 40 else "Standard request"

    if analysis["context_score"] > 0:
        context_label = "Positive external signals"
    elif analysis["context_score"] < 0:
        context_label = "Negative external signals"
    else:
        context_label = "No strong external signals"

    if decision == "pursue":
        decision_label = (
            f"Pursue: strong overall evaluation with a score of {analysis['score']} "
            f"exceeding the threshold of {threshold}."
        )
    else:
        decision_label = (
            f"Ignore: overall evaluation is insufficient with a score of {analysis['score']} "
            f"below the threshold of {threshold}."
        )

    decision_explanation = (
        f"Lead Evaluation:\n"
        f"  - Budget: {budget_label}\n"
        f"  - Request: {request_label}\n"
        f"  - Context: {context_label}\n"
        f"  - Decision: {decision_label}"
    )

    reason = f"Score of {analysis['score']} vs threshold of {threshold} → {decision}. {analysis['analysis_reason']}"
    return {
        "decision": decision,
        "reason": reason,
        "score": analysis["score"],
        "threshold": threshold,
        "decision_explanation": decision_explanation
    }


def run_pipeline(lead):
    st.session_state.threshold = learn_from_memory(
        st.session_state.memory,
        st.session_state.threshold
    )

    research = research_agent(lead)
    analysis = analysis_agent(research)
    result = strategy_agent(analysis, st.session_state.threshold)

    result["external_context"] = research["external_context"]

    st.session_state.memory.append({
        "score": result["score"],
        "decision": result["decision"],
        "outcome": "pending"
    })

    return result

# ── UI ───────────────────────────────────────────────────────────────────────

st.title("AI Lead Evaluation System")
st.markdown("Evaluate business leads using a multi-agent scoring pipeline.")

st.header("Lead Details")
name = st.text_input("Company Name")
request = st.text_input("Request")
budget = st.number_input("Budget ($)", min_value=0, step=1000, value=10000)

if st.button("Evaluate Lead"):
    if not name or not request:
        st.warning("Please fill in all fields.")
    else:
        with st.spinner("Running evaluation..."):
            lead = {"name": name, "request": request, "budget": budget}
            result = run_pipeline(lead)

        st.header("Results")

        if result["decision"] == "pursue":
            st.success(f"PURSUE — {name}")
        else:
            st.error(f"IGNORE — {name}")

        col1, col2 = st.columns(2)
        col1.metric("Score", result["score"])
        col2.metric("Threshold", result["threshold"])

        st.header("Decision Explanation")
        st.markdown(f"```\n{result['decision_explanation']}\n```")

        st.header("External Context")

        context = result["external_context"]
        if "Search unavailable" in context:
            st.warning("External search unavailable.")
        else:
            st.info(context[:300] or "No external context available.")