"""Find a Hospital page: chatbot -> specialty confirmation -> trip details -> results."""

from datetime import date, datetime, time

import streamlit as st

from chatbot.specialty_names import bilingual_name
from integration.chat_service import create_chatbot, llm_configured
from integration.pipeline import (
    day_type, format_specialty, get_specialties, get_start_options, run_pipeline,
)
from interface.components import callout, hospital_card, notice, section, stepper

WELCOME = (
    "Hello, I'm VitaWay. Tell me what's bothering you in your own words, "
    "and I'll suggest a medical specialty. I can't diagnose conditions. "
    "Please don't share names or phone numbers."
)

# Kept for demonstration and testing purposes
PRESETS = [
    ("Normal case", "Cardiology from Central Square, 09:00", "cardiology", "N1", 9),
    ("Harder case", "Oncology (one hospital only) from Technology Park at rush hour",
     "oncology", "N20", 17),
    ("Filtering", "Urology exists, but both hospitals are recorded unavailable",
     "urology", "N1", 9),
    ("Unreachable", "Oncology from the isolated Remote Outskirts Post",
     "oncology", "N25", 9),
]

STATE_KEYS = (
    "stage", "messages", "pending", "specialty", "results",
    "bot", "bot_failed", "manual_choice"
)


# ---------- state ----------

def _init():
    ss = st.session_state

    ss.setdefault("stage", "chat")
    ss.setdefault("messages", [
        {"role": "assistant", "content": WELCOME}
    ])
    ss.setdefault("pending", None)
    ss.setdefault("specialty", None)
    ss.setdefault("results", None)
    ss.setdefault("bot", None)
    ss.setdefault("bot_failed", False)
    ss.setdefault("start_node", "N1")
    ss.setdefault("travel_date", date.today())
    ss.setdefault("travel_time", time(9, 0))


def _say(role, text):
    st.session_state.messages.append({
        "role": role,
        "content": text
    })


def _reset():
    for key in STATE_KEYS:
        st.session_state.pop(key, None)


def _get_bot():
    ss = st.session_state

    if ss.bot is None and not ss.bot_failed:
        ss.bot = create_chatbot()
        ss.bot_failed = ss.bot is None

    return ss.bot


def _t(english, arabic):
    """Pick the chat text in the patient's language."""
    bot = st.session_state.get("bot")
    return arabic if getattr(bot, "arabic", False) else english


def _to_manual(reason=None):
    ss = st.session_state
    ss.stage = "manual"

    text = "I couldn't confidently choose a specialty. Please pick one below."

    if reason:
        text = f"{reason} Please pick a specialty below."

    _say("assistant", _t(text, "اختار التخصص من القايمة اللي تحت."))


def _set_specialty(specialty):
    ss = st.session_state

    ss.specialty = specialty
    ss.stage = "ready"
    ss.results = None

    name = bilingual_name(specialty)

    _say("assistant", _t(
        f"Specialty confirmed: **{name}**. "
        "Now tell me where you are starting from and when you plan to travel.",
        f"تم تأكيد التخصص: **{name}**. "
        "دلوقتي حدد مكانك وميعاد تحركك."
    ))


def _apply(result):
    """Turn a chatbot result dictionary into interface state."""

    ss = st.session_state
    status = result.get("status")

    if status == "question":
        ss.stage = "chat"
        _say("assistant", result["question"])

    elif status == "awaiting_continue":
        ss.stage = "continue"
        _say("assistant", result["message"])

    elif status == "api_error":
        ss.stage = "retry"
        _say("assistant", result["message"])

    elif status == "awaiting_confirmation":
        ss.pending = result["specialty"]
        ss.stage = "confirm"

        name = bilingual_name(result["specialty"])

        _say("assistant", _t(
            f"Based on what you told me, a **{name}** "
            "doctor may be the right fit. This is guidance, not a diagnosis. Do you agree?",
            f"من كلامك، غالبًا التخصص المناسب هو **{name}**. "
            "ده مجرد إرشاد مش تشخيص. موافق؟"
        ))

    elif status == "confirmed":
        _set_specialty(result["specialty"])

    elif status == "emergency":
        ss.stage = "emergency"

    elif status == "manual_selection":
        _to_manual(result.get("message"))

    else:
        _say(
            "assistant",
            result.get("message") or "Something went wrong. Please try again."
        )


def _send(text):
    _say("user", text)

    bot = _get_bot()

    if bot is None:
        _to_manual("The AI assistant isn't available right now.")
        return

    try:
        _apply(bot.process_message(text))

    except Exception:
        _to_manual("The AI assistant had a problem.")


def _answer(agree):
    ss = st.session_state

    _say(
        "user",
        _t("Yes, that's right.", "أيوه، تمام.") if agree
        else _t("No, I'll choose myself.", "لا، هختار بنفسي.")
    )

    try:
        _apply(ss.bot.process_message("yes" if agree else "no"))

    except Exception:
        if agree:
            _set_specialty(ss.pending)
        else:
            _to_manual()


def _continue_chat(keep_going):
    _say(
        "user",
        _t("Continue the conversation", "أكمل المحادثة") if keep_going
        else _t("End and choose myself", "إنهاء وأختار بنفسي")
    )

    try:
        _apply(st.session_state.bot.process_message(
            "continue" if keep_going else "end"
        ))

    except Exception:
        _to_manual("The AI assistant had a problem.")


def _retry_chat(again):
    _say(
        "user",
        _t("Try again", "حاول تاني") if again
        else _t("I'll choose myself", "هختار بنفسي")
    )

    try:
        _apply(st.session_state.bot.process_message(
            "retry" if again else "end"
        ))

    except Exception:
        _to_manual("The AI assistant had a problem.")


def _skip_chat():
    _say("user", "I'd rather choose the specialty myself.")
    st.session_state.stage = "manual"


def _confirm_manual():
    ss = st.session_state

    _say(
        "user",
        f"I choose {bilingual_name(ss.manual_choice)}."
    )

    _set_specialty(ss.manual_choice)


def _change_specialty():
    st.session_state.stage = "manual"
    st.session_state.results = None


def _search():
    ss = st.session_state

    when = datetime.combine(
        ss.travel_date,
        ss.travel_time
    )

    ss.results = run_pipeline(
        ss.specialty,
        ss.start_node,
        when
    )


# ---------- page ----------

def render():
    _init()
    ss = st.session_state

    section(
        "Find a suitable hospital",
        "Tell us about your concern, choose a medical specialty, "
        "and find suitable hospitals based on your location and travel time."
    )

    notice(
        "<b>Note:</b> This demonstration uses sample hospitals and roads. "
        "Hospital availability is based on stored information and is not "
        "live confirmation. Travel times are estimates."
    )

    stepper(
        4 if ss.results
        else 3 if ss.stage == "ready"
        else 2 if ss.stage in ("confirm", "manual")
        else 1
    )

    left, right = st.columns([1.2, 1], gap="large")

    with left:
        _chat_panel()

    with right:
        _trip_panel()

    if ss.results is not None:
        st.divider()
        _results_panel(ss.results)


def _chat_panel():
    ss = st.session_state

    with st.container(border=True):

        st.markdown("### 1 · Your concern")

        if not llm_configured():
            st.caption(
                "AI assistant is currently unavailable. "
                "You can still choose a specialty manually."
            )

        with st.container(height=340, border=False):

            for message in ss.messages:

                avatar = (
                    "🩺"
                    if message["role"] == "assistant"
                    else None
                )

                with st.chat_message(
                    message["role"],
                    avatar=avatar
                ):
                    st.markdown(message["content"])

        if ss.stage == "chat":

            text = st.chat_input(
                "Describe your concern (Arabic or English)…"
            )

            if text and text.strip():
                _send(text.strip())
                st.rerun()

            st.button(
                "Choose a specialty myself",
                on_click=_skip_chat
            )

        elif ss.stage == "continue":

            keep, end = st.columns(2)

            keep.button(
                _t("Continue", "أكمل"),
                type="primary",
                width="stretch",
                on_click=_continue_chat,
                args=(True,)
            )

            end.button(
                _t("Choose myself", "أختار بنفسي"),
                width="stretch",
                on_click=_continue_chat,
                args=(False,)
            )

        elif ss.stage == "retry":

            again, end = st.columns(2)

            again.button(
                _t("Try again", "حاول تاني"),
                type="primary",
                width="stretch",
                on_click=_retry_chat,
                args=(True,)
            )

            end.button(
                _t("Choose myself", "أختار بنفسي"),
                width="stretch",
                on_click=_retry_chat,
                args=(False,)
            )

        elif ss.stage == "confirm":

            st.markdown(
                f"**Suggested specialty:** {bilingual_name(ss.pending)}"
            )

            yes, no = st.columns(2)

            yes.button(
                _t("✓ Yes, use this", "✓ أيوه، تمام"),
                type="primary",
                width="stretch",
                on_click=_answer,
                args=(True,)
            )

            no.button(
                _t("No, choose another", "لا، اختار غيره"),
                width="stretch",
                on_click=_answer,
                args=(False,)
            )

        elif ss.stage == "manual":

            st.selectbox(
                "Choose a medical specialty",
                get_specialties(),
                format_func=bilingual_name,
                key="manual_choice"
            )

            st.button(
                "Confirm specialty",
                type="primary",
                on_click=_confirm_manual
            )

        elif ss.stage == "emergency":

            warning = _t(
                "<b>⚠ This may be an emergency.</b><br>"
                "Contact local emergency services immediately. "
                "Do not wait for hospital recommendations.",
                '<div dir="rtl"><b>⚠ دي ممكن تكون حالة طوارئ.</b><br>'
                "اتصل بالإسعاف (123 في مصر) أو روح أقرب طوارئ حالًا. "
                "متستناش ترشيح المستشفيات.</div>"
            )

            st.markdown(
                f'<div class="emergency">{warning}</div>',
                unsafe_allow_html=True
            )

            st.button(
                "Start over",
                on_click=_reset
            )

        else:

            st.success(
                f"Confirmed specialty: {bilingual_name(ss.specialty)}"
            )

            a, b = st.columns(2)

            a.button(
                "Change specialty",
                on_click=_change_specialty,
                width="stretch"
            )

            b.button(
                "Start over",
                on_click=_reset,
                width="stretch"
            )


def _trip_panel():
    ss = st.session_state

    ready = ss.stage == "ready"
    options = dict(get_start_options())

    with st.container(border=True):

        st.markdown("### 2 · Trip details")

        if not ready:
            st.caption(
                "Confirm your medical specialty first to continue."
            )

        st.selectbox(
            "Starting location",
            list(options),
            format_func=options.get,
            key="start_node",
            disabled=not ready
        )

        d, t = st.columns(2)

        d.date_input(
            "Travel date",
            min_value=date.today(),
            key="travel_date",
            disabled=not ready
        )

        t.time_input(
            "Departure time",
            key="travel_time",
            disabled=not ready,
            step=900
        )

        when = datetime.combine(
            ss.travel_date,
            ss.travel_time
        )

        m1, m2 = st.columns(2)

        m1.metric(
            "Day",
            when.strftime("%A")
        )

        m2.metric(
            "Day type",
            day_type(when)
        )

        st.button(
            "Find suitable hospitals  →",
            type="primary",
            width="stretch",
            disabled=not ready,
            on_click=_search
        )


def _results_panel(r):
    section(
        "Hospital recommendations",
        "Hospitals offering your selected specialty, "
        "ranked by their estimated travel time."
    )

    if r["status"] == "error":
        st.error(r["message"])
        return

    m1, m2, m3, m4 = st.columns(4)

    m1.metric(
        "Specialty",
        format_specialty(r["specialty"])
    )

    m2.metric(
        "Starting point",
        r["start_name"]
    )

    m3.metric(
        "Matching hospitals",
        len(r["results"]) + len(r["unreachable"])
    )

    m4.metric(
        "Reachable hospitals",
        len(r["results"])
    )

    st.caption(
        f'Departure: {r["departure"]:%A %d %b %Y, %H:%M} '
        f'({r["day_type"]}) · Travel times are estimates'
    )

    if r["status"] in ("no_hospitals", "no_route"):
        st.warning(r["message"])

    _nearest_note(r)

    for result in r["results"]:
        hospital_card(result)

    if r["unreachable"]:

        with st.expander(
            f'Hospitals without an available route ({len(r["unreachable"])})',
            expanded=True
        ):

            for item in r["unreachable"]:
                st.markdown(
                    f'- **{item["hospital_name"]}** — {item["reason"]}'
                )

    if r["excluded"]:

        with st.expander(
            f'Other hospitals ({len(r["excluded"])})'
        ):

            for item in r["excluded"]:
                st.markdown(
                    f'- **{item["hospital_name"]}** — {item["reason"]}'
                )


def _nearest_note(r):
    """Explain the difference between the nearest hospital and the recommended one."""

    near = r["nearest"]

    name = (
        f'<b>{near["hospital_name"]}</b> '
        f'({near["distance_km"]} km straight-line)'
    )

    best = r["results"][0] if r["results"] else None

    if near["eligible"] and best and best["hospital_id"] == near["hospital_id"]:

        callout(
            f"The geographically nearest hospital, {name}, "
            "is also the best option here."
        )

    elif near["eligible"]:

        callout(
            f"The nearest hospital is {name}. "
            "Another hospital may be faster to reach based on road conditions."
        )

    elif not near["offers_specialty"]:

        callout(
            f"The nearest hospital is {name}, but it does "
            "<b>not</b> offer this specialty, so VitaWay skipped it."
        )

    else:

        callout(
            f"The nearest hospital is {name}. "
            "It offers this specialty but is recorded as "
            "<b>unavailable</b>, so VitaWay skipped it."
        )