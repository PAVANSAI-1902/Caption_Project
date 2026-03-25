import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Dict, List, Tuple

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from AI_career_copilot_backend.config import AppConfig, get_api_key
from AI_career_copilot_backend.service import CareerCopilotService
from AI_career_copilot_backend.types import UserProfile


MODE_LABELS = {
    "analyze": "Analyze Skill Gap",
    "next_step": "Get Next Step",
    "projects": "Generate Projects",
    "reality_check": "Reality Check",
    "follow_up": "Ask Follow-up Question",
}

CAREER_QUESTION_TEMPLATES = [
    "Given my current skills and target role, what are the top 3 missing skills that most impact interview success?",
    "What should I build this week to prove I am job-ready for this target role?",
    "Review my roadmap and tell me what to remove because it is low-impact for hiring.",
    "How should I answer project-related interview questions based on my current profile?",
    "Create a 2-week sprint plan with daily deliverables aligned to my timeline.",
    "What resume bullets should I write after finishing my next project to maximize recruiter response?",
    "What is the fastest way to move from my current level to interview-ready in 8 weeks?",
]


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def utc_now_compact() -> str:
    return datetime.now(UTC).strftime("%Y%m%d%H%M%S")


def split_skills(raw: str) -> List[str]:
    if not raw:
        return []
    import re

    parts = re.split(r"[\n,;/|]", raw)
    cleaned = []
    seen = set()
    for part in parts:
        value = re.sub(r"\s+", " ", part).strip()
        key = value.lower()
        if value and key not in seen:
            seen.add(key)
            cleaned.append(value)
    return cleaned


def collect_completed_skills(multiselect_values: List[str], manual_entry: str) -> List[str]:
    items = []
    seen = set()
    for skill in multiselect_values + split_skills(manual_entry):
        key = skill.lower()
        if key not in seen:
            seen.add(key)
            items.append(skill)
    return items


def validate_profile(current_skills: str, target_role: str) -> Tuple[bool, str]:
    if not current_skills.strip():
        return False, "Please provide your current skills before running actions."
    if not target_role.strip():
        return False, "Please provide a target job role before running actions."
    return True, ""


def init_state() -> None:
    if "conversation" not in st.session_state:
        st.session_state.conversation = []
    if "outputs" not in st.session_state:
        st.session_state.outputs = {mode: "" for mode in MODE_LABELS}
    if "run_log" not in st.session_state:
        st.session_state.run_log = []
    if "follow_up_draft" not in st.session_state:
        st.session_state.follow_up_draft = ""


@st.cache_resource(show_spinner=False)
def get_service(config: AppConfig) -> CareerCopilotService:
    return CareerCopilotService(config=config)


def build_profile(
    current_skills: str,
    target_role: str,
    completed_skills: List[str],
    timeline: str,
    profile_level: str,
    notes: str,
) -> UserProfile:
    return UserProfile(
        current_skills_text=current_skills,
        target_role=target_role,
        completed_skills=completed_skills,
        timeline=timeline,
        profile_level=profile_level,
        notes=notes,
    )


def append_history(role: str, content: str) -> None:
    st.session_state.conversation.append({"role": role, "content": content})


def run_mode(
    service: CareerCopilotService,
    mode: str,
    profile: UserProfile,
    question: str = "",
    weekly_hours: int = 8,
) -> None:
    metadata = {
        "weekly_available_hours": weekly_hours,
        "session_id": st.session_state.get("session_id", "default"),
        "ui_generated_at": utc_now_iso(),
    }

    context_payload = service.build_context_payload(
        profile=profile,
        history=st.session_state.conversation,
        metadata=metadata,
    )

    user_event = f"Mode: {mode}"
    if question.strip():
        user_event = f"{user_event} | Question: {question.strip()}"
    append_history("user", user_event)

    with st.spinner(f"Running {MODE_LABELS[mode]}..."):
        try:
            response = service.run_mode(mode=mode, context_payload=context_payload, question=question)
            st.session_state.outputs[mode] = response.content
            append_history("assistant", response.content)
            st.session_state.run_log.append(
                {
                    "time": response.created_at,
                    "mode": mode,
                    "latency_ms": response.latency_ms,
                    "model": response.model_name,
                }
            )
            st.success(f"{MODE_LABELS[mode]} completed in {response.latency_ms} ms")
        except Exception as exc:
            msg = f"Request failed: {exc}"
            append_history("assistant", msg)
            st.warning(msg)


def render_run_log() -> None:
    with st.expander("Run Telemetry", expanded=False):
        if not st.session_state.run_log:
            st.caption("No runs yet.")
            return
        st.dataframe(st.session_state.run_log, use_container_width=True, hide_index=True)


def render_history() -> None:
    with st.expander("Conversation Memory", expanded=False):
        if not st.session_state.conversation:
            st.caption("No conversation yet.")
            return
        for idx, msg in enumerate(st.session_state.conversation, start=1):
            speaker = "You" if msg["role"] == "user" else "Copilot"
            st.markdown(f"**{idx}. {speaker}**")
            st.markdown(msg["content"])


def build_export_payload(profile: UserProfile) -> Dict:
    return {
        "profile": profile.to_dict(),
        "outputs": st.session_state.outputs,
        "run_log": st.session_state.run_log,
        "conversation": st.session_state.conversation,
        "exported_at": utc_now_iso(),
    }


def main() -> None:
    st.set_page_config(page_title="AI Career Copilot", page_icon="AC", layout="wide")
    init_state()
    st.session_state.setdefault("session_id", utc_now_compact())

    config = AppConfig.load(ROOT_DIR)
    service = get_service(config)

    st.title("AI Career Copilot - Production Workspace")
    st.caption("Dynamic skill-gap intelligence, adaptive planning, and execution-grade next actions.")

    with st.sidebar:
        st.subheader("System Control")
        api_key_present = bool(get_api_key())
        st.write(f"API key status: {'Available' if api_key_present else 'Missing'}")
        st.write(f"Model: {config.model_name}")
        st.write(f"Session ID: {st.session_state.session_id}")
        if st.button("Clear Conversation", use_container_width=True):
            st.session_state.conversation = []
            st.success("Conversation memory cleared")
        if st.button("Reset Outputs", use_container_width=True):
            st.session_state.outputs = {mode: "" for mode in MODE_LABELS}
            st.session_state.run_log = []
            st.success("Outputs reset")

    with st.container(border=True):
        st.subheader("Career Profile")
        col_a, col_b = st.columns([1.5, 1])

        with col_a:
            current_skills = st.text_area(
                "Current Skills",
                placeholder="Python, SQL, ML fundamentals, APIs, Docker...",
                height=140,
            )
            target_role = st.text_input(
                "Target Job Role",
                placeholder="Machine Learning Engineer / Backend Engineer / Data Scientist",
            )
            notes = st.text_area(
                "Context Notes",
                placeholder="Deadlines, constraints, preferred domain, learning style, location",
                height=100,
            )

        with col_b:
            parsed_skills = split_skills(current_skills)
            selected_completed = st.multiselect("Completed Skills", options=parsed_skills)
            manual_completed = st.text_area(
                "Additional Completed Skills",
                placeholder="Add one per line or comma separated",
                height=90,
            )
            timeline = st.radio(
                "Goal Timeline",
                options=["Short-term (0-3 months)", "Long-term (4-12 months)"],
            )
            profile_level = st.selectbox(
                "Current Level",
                ["Beginner", "Early Intermediate", "Intermediate", "Advanced"],
                index=1,
            )
            weekly_hours = st.slider("Weekly Availability (hours)", min_value=3, max_value=35, value=8)

    completed_skills = collect_completed_skills(selected_completed, manual_completed)
    profile = build_profile(
        current_skills=current_skills,
        target_role=target_role,
        completed_skills=completed_skills,
        timeline=timeline,
        profile_level=profile_level,
        notes=notes,
    )

    is_valid, error_msg = validate_profile(current_skills, target_role)

    st.subheader("Action Modes")
    m1, m2, m3, m4, m5 = st.columns(5)
    click_analyze = m1.button(MODE_LABELS["analyze"], use_container_width=True)
    click_next = m2.button(MODE_LABELS["next_step"], use_container_width=True)
    click_projects = m3.button(MODE_LABELS["projects"], use_container_width=True)
    click_reality = m4.button(MODE_LABELS["reality_check"], use_container_width=True)
    click_followup = m5.button(MODE_LABELS["follow_up"], use_container_width=True)

    q1, q2 = st.columns([2, 1])
    with q1:
        selected_template = st.selectbox(
            "Career Question Templates",
            options=["Select a high-value career question template"] + CAREER_QUESTION_TEMPLATES,
            index=0,
        )
        if selected_template != "Select a high-value career question template":
            st.session_state.follow_up_draft = selected_template
        follow_up_question = st.text_area(
            "Follow-up Career Question",
            key="follow_up_draft",
            placeholder="Ask a specific career question about roadmap, projects, interviews, resume, or hiring readiness.",
            height=100,
        )
    with q2:
        click_run_core = st.button("Run Core Sequence", use_container_width=True)

    if st.session_state.run_log:
        latest = st.session_state.run_log[-1]
        st.caption(
            f"Last run: {latest['mode']} | latency {latest['latency_ms']} ms | model {latest['model']} | {latest['time']}"
        )

    if not is_valid and (
        click_analyze
        or click_next
        or click_projects
        or click_reality
        or click_followup
        or click_run_core
        or bool(follow_up_question)
    ):
        st.warning(error_msg)
    elif is_valid:
        if click_analyze:
            run_mode(service, "analyze", profile, weekly_hours=weekly_hours)
        if click_next:
            run_mode(service, "next_step", profile, weekly_hours=weekly_hours)
        if click_projects:
            run_mode(service, "projects", profile, weekly_hours=weekly_hours)
        if click_reality:
            run_mode(service, "reality_check", profile, weekly_hours=weekly_hours)
        if click_followup:
            if follow_up_question:
                run_mode(service, "follow_up", profile, question=follow_up_question, weekly_hours=weekly_hours)
            else:
                st.warning("Add a follow-up question in chat input first")
        if follow_up_question and not click_followup:
            run_mode(service, "follow_up", profile, question=follow_up_question, weekly_hours=weekly_hours)
        if click_run_core:
            run_mode(service, "analyze", profile, weekly_hours=weekly_hours)
            run_mode(service, "next_step", profile, weekly_hours=weekly_hours)
            run_mode(service, "projects", profile, weekly_hours=weekly_hours)
            run_mode(service, "reality_check", profile, weekly_hours=weekly_hours)

    st.subheader("Output Center")
    t1, t2, t3, t4 = st.tabs(
        [
            "Skill Gap",
            "Next Step",
            "Projects",
            "Reality Check",
        ]
    )
    with t1:
        st.markdown(st.session_state.outputs.get("analyze", "") or "Run Analyze Skill Gap")
    with t2:
        st.markdown(st.session_state.outputs.get("next_step", "") or "Run Get Next Step")
    with t3:
        st.markdown(st.session_state.outputs.get("projects", "") or "Run Generate Projects")
    with t4:
        st.markdown(st.session_state.outputs.get("reality_check", "") or "Run Reality Check")

    st.subheader("Progress Insights")
    current_count = len(profile.current_skills_list)
    completed_count = len(profile.completed_skills)
    progress = (completed_count / current_count) if current_count > 0 else 0
    p1, p2, p3 = st.columns(3)
    p1.metric("Current Skills", current_count)
    p2.metric("Completed Skills", completed_count)
    p3.metric("Coverage", f"{int(progress * 100)}%")

    export_payload = build_export_payload(profile)
    export_json = json.dumps(export_payload, ensure_ascii=True, indent=2)
    export_markdown = "\n\n".join(
        [
            "# AI Career Copilot Export",
            f"- Exported at: {export_payload['exported_at']}",
            f"- Target role: {profile.target_role}",
            "## Skill Gap Analysis",
            st.session_state.outputs.get("analyze", ""),
            "## Next Step",
            st.session_state.outputs.get("next_step", ""),
            "## Projects",
            st.session_state.outputs.get("projects", ""),
            "## Reality Check",
            st.session_state.outputs.get("reality_check", ""),
        ]
    )

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            "Download Session JSON",
            data=export_json,
            file_name="career_copilot_session.json",
            mime="application/json",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "Download Report Markdown",
            data=export_markdown,
            file_name="career_copilot_report.md",
            mime="text/markdown",
            use_container_width=True,
        )

    render_run_log()
    render_history()


if __name__ == "__main__":
    main()
