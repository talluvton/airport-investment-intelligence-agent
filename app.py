from __future__ import annotations

import asyncio
import logging
import os
import tempfile
from pathlib import Path
from typing import Any

import gradio as gr
from agents import Runner, SQLiteSession, trace
from dotenv import load_dotenv
from openai import OpenAI


# ---------------------------------------------------------
# Environment
# ---------------------------------------------------------

load_dotenv()


# ---------------------------------------------------------
# Application imports
# ---------------------------------------------------------

from airport_intelligence.agent import (
    airport_investment_agent,
)
from airport_intelligence.config import (
    DATA_DIR,
)


# ---------------------------------------------------------
# Logging
# ---------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    ),
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# OpenAI audio client
# ---------------------------------------------------------
#
# Voice is intentionally a thin I/O layer:
# microphone -> transcription -> the SAME airport agent -> TTS.
# The agent, deterministic tools, and SQLite conversation session
# are shared with normal text chat.
# ---------------------------------------------------------

_openai = OpenAI()

TRANSCRIPTION_MODEL = "gpt-transcribe"
TTS_MODEL = "gpt-4o-mini-tts"
TTS_VOICE = "marin"


# ---------------------------------------------------------
# Session storage
# ---------------------------------------------------------

SESSIONS_DB_PATH = (
    DATA_DIR
    / "airport_agent_sessions.db"
)


# ---------------------------------------------------------
# UI styling
# ---------------------------------------------------------

CUSTOM_CSS = """
body {
    background:
        linear-gradient(
            180deg,
            #f5f8fc 0%,
            #f8fbff 50%,
            #ffffff 100%
        );
}

.gradio-container {
    max-width: 1280px !important;
    margin: 0 auto !important;
    padding: 24px !important;
}


/* -------------------------------------------------------
   Main application card
------------------------------------------------------- */

.main-card {
    background: rgba(255, 255, 255, 0.96);
    border: 1px solid #e2e8f0;
    border-radius: 24px;
    box-shadow:
        0 14px 36px rgba(15, 23, 42, 0.06);
    padding: 22px;
}


/* -------------------------------------------------------
   Hero
------------------------------------------------------- */

.hero {
    background:
        linear-gradient(
            135deg,
            #eaf2ff 0%,
            #eef4ff 55%,
            #f5f7ff 100%
        );

    color: #0f172a;
    border: 1px solid #d9e6fb;
    border-radius: 22px;
    padding: 30px 34px;
    margin-bottom: 18px;

    box-shadow:
        0 8px 20px rgba(30, 41, 59, 0.05);

    position: relative;
    overflow: hidden;
}

.hero::after {
    content: "";
    position: absolute;
    width: 180px;
    height: 180px;
    border-radius: 50%;
    background: rgba(59, 130, 246, 0.06);
    right: -50px;
    top: -70px;
}

.hero-title {
    margin: 0 0 10px 0;
    font-size: 2rem;
    font-weight: 750;
    letter-spacing: -0.02em;
    color: #0f172a;
}

.hero-description {
    margin: 0;
    max-width: 850px;
    font-size: 1rem;
    line-height: 1.65;
    color: #1e293b;
}

.hero-subnote {
    margin-top: 13px;
    max-width: 850px;
    font-size: 0.91rem;
    line-height: 1.5;
    color: #475569;
}


/* -------------------------------------------------------
   Info cards
------------------------------------------------------- */

.quick-info {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-bottom: 18px;
}

.quick-info-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 16px;
    padding: 15px 17px;
    min-height: 90px;

    transition:
        transform 0.15s ease,
        box-shadow 0.15s ease,
        border-color 0.15s ease;
}

.quick-info-card:hover {
    transform: translateY(-2px);
    box-shadow:
        0 8px 18px rgba(15, 23, 42, 0.06);
    border-color: #cbd5e1;
}

.quick-info-title {
    display: block;
    color: #1d4ed8;
    font-weight: 700;
    font-size: 0.95rem;
    margin-bottom: 6px;
}

.quick-info-text {
    color: #475569;
    font-size: 0.88rem;
    line-height: 1.45;
}


/* -------------------------------------------------------
   Section label
------------------------------------------------------- */

.section-heading {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 4px 0 10px 2px;
    color: #1e3a8a;
    font-weight: 700;
    font-size: 0.95rem;
}


/* -------------------------------------------------------
   Chat
------------------------------------------------------- */

#airport-chat {
    border: 1px solid #e2e8f0 !important;
    border-radius: 18px !important;
    overflow: hidden;
    background: #ffffff !important;
    box-shadow:
        0 8px 20px rgba(15, 23, 42, 0.04);
    margin-bottom: 10px !important;
}


/* -------------------------------------------------------
   Unified text + microphone input

   We deliberately do NOT use gr.ChatInterface here.
   ChatInterface creates its own footer/input wrapper, which was
   the source of the gray strip above and below the textbox.
------------------------------------------------------- */

#airport-input {
    background: #ffffff !important;
    border: 1.5px solid #94a3b8 !important;
    border-radius: 14px !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06) !important;
    overflow: hidden !important;
    margin: 0 !important;
    padding: 0 !important;
}

#airport-input:hover {
    border-color: #64748b !important;
}

#airport-input:focus-within {
    border-color: #2563eb !important;
    box-shadow:
        0 0 0 3px rgba(37, 99, 235, 0.10) !important;
}

#airport-input > div,
#airport-input .wrap,
#airport-input .container,
#airport-input .form,
#airport-input .input-container {
    background: transparent !important;
    border: 0 !important;
    box-shadow: none !important;
    margin: 0 !important;
}

#airport-input textarea {
    background: transparent !important;
    border: 0 !important;
    outline: 0 !important;
    box-shadow: none !important;
    min-height: 52px !important;
    padding: 14px 16px !important;
}

#airport-input textarea::placeholder {
    color: #94a3b8 !important;
    opacity: 1;
}


/* -------------------------------------------------------
   Example buttons
------------------------------------------------------- */

.example-row {
    margin-top: 8px !important;
    gap: 8px !important;
}

.example-button {
    font-size: 0.82rem !important;
    min-height: 38px !important;
}


/* -------------------------------------------------------
   Voice output
------------------------------------------------------- */

#voice-output {
    margin-top: 10px !important;
}

.voice-note {
    color: #64748b;
    font-size: 0.78rem;
    margin: 5px 2px 0 2px;
}


/* -------------------------------------------------------
   Buttons
------------------------------------------------------- */

button {
    border-radius: 12px !important;
    transition:
        transform 0.12s ease,
        box-shadow 0.12s ease !important;
}

button:hover {
    transform: translateY(-1px);
}


/* -------------------------------------------------------
   Footer
------------------------------------------------------- */

.app-footer-note {
    text-align: center;
    color: #64748b;
    font-size: 0.8rem;
    margin-top: 14px;
    line-height: 1.5;
}


/* -------------------------------------------------------
   Responsive
------------------------------------------------------- */

@media (max-width: 900px) {

    .quick-info {
        grid-template-columns: 1fr;
    }

    .hero {
        padding: 24px;
    }

    .hero-title {
        font-size: 1.55rem;
    }

    .gradio-container {
        padding: 12px !important;
    }

    .main-card {
        padding: 14px;
    }
}
"""


# ---------------------------------------------------------
# Agent session helpers
# ---------------------------------------------------------

def _get_session(
    session_hash: str,
) -> SQLiteSession:
    """
    Return the persistent Agents SDK session associated
    with one Gradio browser session.
    """

    return SQLiteSession(
        f"gradio-{session_hash}",
        str(SESSIONS_DB_PATH),
    )


def _require_session_hash(
    request: gr.Request,
) -> str:
    if (
        request is None
        or not request.session_hash
    ):
        raise RuntimeError(
            "Could not determine the conversation session."
        )

    return request.session_hash


# ---------------------------------------------------------
# Voice helpers
# ---------------------------------------------------------

def _extract_audio_path(
    file_value: Any,
) -> str | None:
    """
    Extract a local path from the different file shapes
    Gradio may provide for MultimodalTextbox files.
    """

    if file_value is None:
        return None

    if isinstance(file_value, str):
        return file_value

    if isinstance(file_value, Path):
        return str(file_value)

    if isinstance(file_value, dict):
        path = file_value.get("path")
        return str(path) if path else None

    path = getattr(file_value, "path", None)
    return str(path) if path else None


def _parse_multimodal_message(
    message: Any,
) -> tuple[str, str | None]:
    """
    Return typed text and an optional microphone recording path.
    """

    if message is None:
        return "", None

    if isinstance(message, str):
        return message.strip(), None

    if isinstance(message, dict):
        text = str(
            message.get("text") or ""
        ).strip()
        files = message.get("files") or []
    else:
        text = str(
            getattr(message, "text", "") or ""
        ).strip()
        files = getattr(message, "files", None) or []

    audio_path = None

    if files:
        first_file = (
            files[0]
            if isinstance(files, (list, tuple))
            else files
        )
        audio_path = _extract_audio_path(first_file)

    return text, audio_path


async def _transcribe_audio(
    audio_path: str,
) -> str:
    """
    Transcribe one completed browser microphone recording.
    """

    def _call_api() -> str:
        with open(audio_path, "rb") as audio_file:
            transcription = (
                _openai.audio.transcriptions.create(
                    model=TRANSCRIPTION_MODEL,
                    file=audio_file,
                    prompt=(
                        "US airport investment and aviation analysis. "
                        "Preserve airport codes such as SFO, LAX, SNA, "
                        "ANC, HNL, BOS, JFK, ORD, and FAA/BTS terminology."
                    ),
                )
            )

        return str(transcription.text).strip()

    return await asyncio.to_thread(_call_api)


async def _synthesize_speech(
    text: str,
) -> str:
    """
    Generate an MP3 voice response for a voice-originated turn.
    """

    def _call_api() -> str:
        fd, output_path = tempfile.mkstemp(
            prefix="airport-agent-voice-",
            suffix=".mp3",
        )
        os.close(fd)

        with (
            _openai.audio.speech
            .with_streaming_response
            .create(
                model=TTS_MODEL,
                voice=TTS_VOICE,
                input=text,
                instructions=(
                    "Speak clearly and professionally, like an airport "
                    "investment analyst presenting concise decision-support "
                    "findings. Read airport codes distinctly."
                ),
            )
        ) as response:
            response.stream_to_file(output_path)

        return output_path

    return await asyncio.to_thread(_call_api)


# ---------------------------------------------------------
# Core turn runner
# ---------------------------------------------------------

async def _run_agent_turn(
    user_text: str,
    request: gr.Request,
) -> str:
    """
    Run the SAME airport agent used by both text and voice turns.
    """

    session_hash = _require_session_hash(request)
    session = _get_session(session_hash)

    with trace(
        workflow_name="Airport Investment Intelligence",
        group_id=session_hash,
        metadata={
            "interface": "gradio",
            "agent": "airport_investment",
        },
    ):
        result = await Runner.run(
            airport_investment_agent,
            user_text,
            session=session,
        )

    return str(result.final_output)


# ---------------------------------------------------------
# Unified text / voice handler
# ---------------------------------------------------------

async def submit_message(
    message: Any,
    history: list[dict[str, Any]] | None,
    request: gr.Request,
):
    """
    Handle either:
      - a normal typed question, or
      - a microphone recording from the same input box.

    Voice turns are transcribed, sent to the same agent/session,
    displayed in the chat, and also synthesized back to speech.
    """

    history = list(history or [])

    typed_text, audio_path = (
        _parse_multimodal_message(message)
    )

    voice_turn = bool(audio_path)

    try:
        if voice_turn:
            transcription = await _transcribe_audio(
                audio_path
            )

            if typed_text:
                user_text = (
                    f"{typed_text}\n\n"
                    f"Voice transcription: {transcription}"
                )
                visible_user_text = (
                    f"🎤 {transcription}\n\n"
                    f"{typed_text}"
                )
            else:
                user_text = transcription
                visible_user_text = (
                    f"🎤 {transcription}"
                )
        else:
            user_text = typed_text
            visible_user_text = typed_text

        if not user_text.strip():
            return (
                gr.MultimodalTextbox(
                    value=None,
                    interactive=True,
                ),
                history,
                None,
            )

        history.append(
            {
                "role": "user",
                "content": visible_user_text,
            }
        )

        assistant_text = await _run_agent_turn(
            user_text,
            request,
        )

        history.append(
            {
                "role": "assistant",
                "content": assistant_text,
            }
        )

        voice_response_path = None

        # Speak answers only when the user initiated the turn by voice.
        # Typed chat stays quiet.
        if voice_turn:
            try:
                voice_response_path = (
                    await _synthesize_speech(
                        assistant_text
                    )
                )
            except Exception:
                logger.exception(
                    "Text-to-speech generation failed."
                )

        return (
            gr.MultimodalTextbox(
                value=None,
                interactive=True,
            ),
            history,
            voice_response_path,
        )

    except Exception:
        logger.exception(
            "Agent or voice request failed."
        )

        history.append(
            {
                "role": "assistant",
                "content": (
                    "I couldn't complete that analysis. "
                    "Please try again, or use a three-letter "
                    "US airport code such as SFO, LAX, BOS, "
                    "ANC, or SNA."
                ),
            }
        )

        return (
            gr.MultimodalTextbox(
                value=None,
                interactive=True,
            ),
            history,
            None,
        )


# ---------------------------------------------------------
# Example handler
# ---------------------------------------------------------

async def submit_example(
    prompt: str,
    history: list[dict[str, Any]] | None,
    request: gr.Request,
):
    """
    Run a predefined example as a normal text turn.
    """

    history = list(history or [])

    history.append(
        {
            "role": "user",
            "content": prompt,
        }
    )

    try:
        assistant_text = await _run_agent_turn(
            prompt,
            request,
        )
    except Exception:
        logger.exception(
            "Example request failed."
        )
        assistant_text = (
            "I couldn't complete that analysis. "
            "Please try again."
        )

    history.append(
        {
            "role": "assistant",
            "content": assistant_text,
        }
    )

    return history, None


# ---------------------------------------------------------
# Clear conversation
# ---------------------------------------------------------

async def clear_conversation(
    request: gr.Request,
):
    """
    Clear both visible Gradio history and Agents SDK memory.
    """

    if (
        request is not None
        and request.session_hash
    ):
        session = _get_session(
            request.session_hash
        )
        await session.clear_session()

    return (
        [],
        gr.MultimodalTextbox(
            value=None,
            interactive=True,
        ),
        None,
    )


# ---------------------------------------------------------
# UI
# ---------------------------------------------------------

with gr.Blocks(
    theme=gr.themes.Soft(
        primary_hue="blue",
        secondary_hue="indigo",
        neutral_hue="slate",
    ),
    css=CUSTOM_CSS,
    fill_height=True,
    title="Airport Investment Intelligence Agent",
) as demo:

    with gr.Column(
        elem_classes=["main-card"]
    ):

        # -------------------------------------------------
        # Hero
        # -------------------------------------------------

        gr.HTML(
            """
            <div class="hero">

                <div class="hero-title">
                    ✈️ Airport Investment Intelligence Agent
                </div>

                <div class="hero-description">
                    Decision-support intelligence for evaluating
                    US airport modernization and
                    capacity-expansion opportunities.
                </div>

                <div class="hero-subnote">
                    AI interprets and explains.
                    Deterministic analytics calculate airport rankings,
                    congestion metrics, demand indicators,
                    route-network KPIs, and capacity-gap proxies
                    using BTS and FAA data.
                </div>

            </div>
            """
        )

        # -------------------------------------------------
        # Capability cards
        # -------------------------------------------------

        gr.HTML(
            """
            <div class="quick-info">

                <div class="quick-info-card">
                    <span class="quick-info-title">
                        📈 Investment Opportunity
                    </span>
                    <span class="quick-info-text">
                        Rank airports using observed utilization,
                        historical growth, future demand,
                        operational pressure, and market scale.
                    </span>
                </div>

                <div class="quick-info-card">
                    <span class="quick-info-title">
                        🚦 Capacity Intelligence
                    </span>
                    <span class="quick-info-text">
                        Compare load factors, delays,
                        taxi-out times, cancellations,
                        and implied capacity gaps.
                    </span>
                </div>

                <div class="quick-info-card">
                    <span class="quick-info-title">
                        🛫 Route & Demand Analysis
                    </span>
                    <span class="quick-info-text">
                        Explore long-haul flight share,
                        route networks, historical demand,
                        and FAA forecast growth.
                    </span>
                </div>

            </div>
            """
        )

        gr.HTML(
            """
            <div class="section-heading">
                💬 Ask by text or microphone
            </div>
            """
        )

        # -------------------------------------------------
        # Chatbot
        # -------------------------------------------------

        chatbot = gr.Chatbot(
            height=520,
            placeholder=(
                "Ask about airport expansion opportunities, "
                "capacity pressure, demand growth, "
                "long-haul traffic, or implied capacity gaps."
            ),
            buttons=[
                "copy",
                "copy_all",
            ],
            elem_id="airport-chat",
        )

        # -------------------------------------------------
        # Unified text + microphone input
        # -------------------------------------------------
        #
        # The microphone button is built into this input.
        # No ChatInterface wrapper = no gray separator bar.
        # -------------------------------------------------

        chat_input = gr.MultimodalTextbox(
            sources=["microphone"],
            file_types=["audio"],
            file_count="single",
            placeholder=(
                "Ask a question about a US airport, "
                "or use the microphone..."
            ),
            show_label=False,
            container=False,
            lines=1,
            max_lines=5,
            autofocus=True,
            submit_btn="Send",
            elem_id="airport-input",
        )

        # -------------------------------------------------
        # Voice response
        # -------------------------------------------------

        voice_output = gr.Audio(
            label="🔊 AI-generated voice response",
            autoplay=True,
            interactive=False,
            visible=True,
            elem_id="voice-output",
        )

        gr.HTML(
            """
            <div class="voice-note">
                Voice responses are AI-generated. Spoken output is produced
                only for turns submitted with the microphone.
            </div>
            """
        )

        # -------------------------------------------------
        # Submit text or voice
        # -------------------------------------------------

        chat_input.submit(
            fn=submit_message,
            inputs=[
                chat_input,
                chatbot,
            ],
            outputs=[
                chat_input,
                chatbot,
                voice_output,
            ],
            concurrency_limit=4,
            show_progress="minimal",
        )

        # -------------------------------------------------
        # Examples
        # -------------------------------------------------

        gr.HTML(
            """
            <div class="section-heading" style="margin-top: 14px;">
                Try an example
            </div>
            """
        )

        with gr.Row(
            elem_classes=["example-row"]
        ):
            example_new_england = gr.Button(
                "New England expansion",
                elem_classes=["example-button"],
            )
            example_congestion = gr.Button(
                "LAX vs SNA congestion",
                elem_classes=["example-button"],
            )
            example_anchorage = gr.Button(
                "Anchorage long-haul",
                elem_classes=["example-button"],
            )
            example_sfo = gr.Button(
                "SFO capacity gap",
                elem_classes=["example-button"],
            )

        example_prompts = {
            example_new_england: (
                "Which airports in New England are "
                "strong candidates for terminal expansion?"
            ),
            example_congestion: (
                "Compare LAX and SNA congestion levels. "
                "Which airport is under more capacity pressure?"
            ),
            example_anchorage: (
                "What percentage of long-haul flights "
                "are out of Anchorage airport?"
            ),
            example_sfo: (
                "What is unmet flight demand at SFO "
                "airport and why?"
            ),
        }

        # Each example button executes immediately, matching the
        # previous run_examples_on_click behavior.
        for button, prompt in example_prompts.items():
            prompt_state = gr.State(prompt)
            button.click(
                fn=submit_example,
                inputs=[
                    prompt_state,
                    chatbot,
                ],
                outputs=[
                    chatbot,
                    voice_output,
                ],
                concurrency_limit=4,
                show_progress="minimal",
            )

        # -------------------------------------------------
        # Clear conversation
        # -------------------------------------------------

        clear_button = gr.Button(
            "Clear conversation",
            variant="secondary",
            size="sm",
        )

        clear_button.click(
            fn=clear_conversation,
            inputs=None,
            outputs=[
                chatbot,
                chat_input,
                voice_output,
            ],
            queue=False,
        )

        # -------------------------------------------------
        # Footer
        # -------------------------------------------------

        gr.HTML(
            """
            <div class="app-footer-note">
                Public aviation data from BTS and FAA ·
                Quantitative decisions are calculated
                deterministically ·
                Source freshness is verified against
                official data when supported
            </div>
            """
        )


# ---------------------------------------------------------
# Run
# ---------------------------------------------------------

if __name__ == "__main__":
    demo.launch()