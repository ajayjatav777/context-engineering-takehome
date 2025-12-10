
from dnd.agents import SessionLogger


def format_session_replay(session_id: str):
    """
    Display a formatted replay of a game session

    Args:
        session_id: The session to replay
    """
    logger = SessionLogger()
    events = logger.get_session_log(session_id)

    if not events:
        print(f"\n❌ No session found with ID: {session_id}\n")
        return

    print(f"\n{'=' * 80}")
    print(f"📖 SESSION REPLAY: {session_id}")
    print(f"{'=' * 80}\n")

    for event in events:
        timestamp = event.get('timestamp', 'N/A')[:19]

        if event.get('event') == 'session_start':
            print(f"🎬 SESSION START - {timestamp}")
            print(f"\n{event['initial_scene']}\n")
            char = event['character']
            print(f"Character: {char['name']} the {char['class']}")
            print(f"HP: {char['hp']}/{char['max_hp']}")
            print(f"Inventory: {', '.join(char['inventory'])}\n")

        elif event.get('agent') == 'Player':
            turn = event.get('turn', '?')
            print(f"\n{'─' * 80}")
            print(f"Turn {turn}")
            print(f"{'─' * 80}\n")
            print(f"⚔️  PLAYER ACTION:")
            print(f"   {event['action']}")

            char_state = event.get('character_state', {})
            if char_state:
                print(f"   [HP: {char_state.get('hp', '?')}/{char_state.get('max_hp', '?')}]")

        elif event.get('agent') == 'GM':
            print(f"\n🎲 GM OUTCOME:")
            print(f"   {event['gm_outcome']}\n")

        elif event.get('event') == 'session_end':
            print(f"{'=' * 80}")
            print(f"🏁 SESSION END - {timestamp}")
            print(f"Total Turns: {event['total_turns']}")
            final_char = event['final_character_state']
            print(f"Final HP: {final_char['hp']}/{final_char['max_hp']}")
            print(f"{'=' * 80}\n")


def export_session_to_markdown(session_id: str, output_file: str = None):
    """
    Export a session replay to a Markdown file

    Args:
        session_id: The session to export
        output_file: Output filename (defaults to session_id.md)
    """
    if output_file is None:
        output_file = f"{session_id}.md"

    logger = SessionLogger()
    events = logger.get_session_log(session_id)

    if not events:
        print(f"❌ No session found with ID: {session_id}")
        return

    with open(output_file, 'w') as f:
        f.write(f"# D&D Session: {session_id}\n\n")

        for event in events:
            if event.get('event') == 'session_start':
                f.write(f"## Session Start\n\n")
                f.write(f"**Scene:** {event['initial_scene']}\n\n")
                char = event['character']
                f.write(f"**Character:** {char['name']} the {char['class']}\n")
                f.write(f"**HP:** {char['hp']}/{char['max_hp']}\n")
                f.write(f"**Inventory:** {', '.join(char['inventory'])}\n\n")

            elif event.get('agent') == 'Player':
                turn = event.get('turn', '?')
                f.write(f"## Turn {turn}\n\n")
                f.write(f"**Player Action:**\n")
                f.write(f"> {event['action']}\n\n")

            elif event.get('agent') == 'GM':
                f.write(f"**GM Outcome:**\n")
                f.write(f"> {event['gm_outcome']}\n\n")

            elif event.get('event') == 'session_end':
                f.write(f"## Session End\n\n")
                f.write(f"**Total Turns:** {event['total_turns']}\n")
                final_char = event['final_character_state']
                f.write(f"**Final HP:** {final_char['hp']}/{final_char['max_hp']}\n")

    print(f"✅ Session exported to: {output_file}")