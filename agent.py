# agent.py
import os
from dotenv import load_dotenv
from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions, ChatContext, ChatMessage
from livekit.plugins import google, noise_cancellation
import threading

# Import your custom modules
from Jarvis_prompts import instructions_prompt, Reply_prompts
from memory_loop import MemoryExtractor
from jarvis_reasoning import thinking_capability
from Jarvis_main_gui import start_hud_gui 

# 🚀 NEW: Music system import
from webbrowser import handle_music_command

load_dotenv(".env")


class Assistant(Agent):
    def __init__(self, chat_ctx) -> None:
        super().__init__(
            chat_ctx=chat_ctx,
            instructions=instructions_prompt,
            llm=google.beta.realtime.RealtimeModel(voice="Charon"),
            tools=[thinking_capability],
        )


async def entrypoint(ctx: agents.JobContext):

    session = AgentSession(
        preemptive_generation=True
    )

    # getting the current memory chat
    current_ctx = session.history.items

    # Start the LiveKit session
    await session.start(
        room=ctx.room,
        agent=Assistant(chat_ctx=current_ctx),
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC()
        ),
    )

    # Generate initial reply
    await session.generate_reply(
        instructions=Reply_prompts
    )

    # Memory system
    conv_ctx = MemoryExtractor()
    await conv_ctx.run(current_ctx)

    # 🚀🚀🚀 AI → Command Execution Loop (CRITICAL)
    async for msg in session.receive_events():
        if isinstance(msg, ChatMessage):
            ai_text = msg.text.lower()

            # Pass message to music controller
            result = handle_music_command(ai_text)

            if result:
                print("[Jarvis-MUSIC] ", result)
                continue  # prevent agent from hallucinating duplicate replies


if __name__ == "__main__":
    # --- LAUNCH GUI IN A SEPARATE THREAD ---
    
    print("🚀 Preparing to launch J.A.R.V.I.S HUD and LiveKit Agent Worker...")

    gui_thread = threading.Thread(target=start_hud_gui, daemon=True)
    gui_thread.start()

    print("✅ J.A.R.V.I.S HUD thread started.")

    # Start the LiveKit Worker
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))

    print("LiveKit Agent Worker stopped.")
