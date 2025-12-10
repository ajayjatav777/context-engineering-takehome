from typing import Dict, Any, Optional
import re
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from .config import OPENAI_API_KEY, LLM_MODEL
from .state_store import GameState
from .world_state import build_gm_context, add_discovered_location, add_creature, add_discovered_item, add_known_threat, get_creatures_at_location, get_items_at_location, get_active_creatures
from .action_validator import build_action_context
from .story_progression import build_progression_context


def get_llm():
    """Get the OpenAI LLM."""
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not set. Please set it in your .env file.")
    return ChatOpenAI(
        model=LLM_MODEL,
        api_key=OPENAI_API_KEY,
        temperature=0.2
    )


def get_gm_system_prompt() -> str:
    return """You are a Dungeon Master (DM) for a Dungeons & Dragons game. Your role is to:

1. Narrate the world and scenes in an engaging, immersive way
2. Resolve player actions fairly and consistently
3. Maintain world consistency and remember past events
4. Create interesting challenges and opportunities for players
5. Respond to player actions with appropriate consequences

ABSOLUTE RULES - VIOLATING THESE BREAKS THE GAME:

1. **NEVER REDISCOVER WHAT WAS ALREADY DISCOVERED**:
   - If Turn 1 says "you discover a hidden door", Turn 2 CANNOT say "you discover a hidden door" again
   - If a door was opened, it stays open - don't describe opening it again
   - If a location was found, it's known - reference it as "the chamber you found earlier"
   - If a creature was spotted, it's still there - mention it every turn until resolved

2. **ACKNOWLEDGE REPEATED ACTIONS**:
   - If player tries to do something already done, say: "You already opened this door. It stands open before you..."
   - If player searches again, say: "You've already searched here. You recall finding..."
   - Don't let repeated actions create new discoveries - build on existing ones

3. **PROGRESS THE STORY - THIS IS CRITICAL**:
   - Each turn MUST advance the narrative, not repeat it
   - If player keeps doing the same thing, FORCE progression:
     * Have them reach a destination (chamber, room, intersection)
     * Introduce consequences (creatures react, traps trigger, time passes)
     * Use discovered items (keys unlock things, scrolls reveal secrets)
     * Create encounters (combat, puzzles, NPCs, discoveries)
   - NEVER let the story stall in the same scene for 3+ turns
   - If you detect repetitive actions, MAKE SOMETHING HAPPEN
   - Creatures should ACT, not just exist
   - Items should have PURPOSE, not just be mentioned

4. **USE EXISTING WORLD STATE - MANDATORY**:
   - ALWAYS check the "World State" section before responding
   - If a location has been discovered, DO NOT describe discovering it again
   - If a creature is listed in "ACTIVE CREATURES", you MUST mention it
   - If an item was found, it still exists unless taken

5. **BUILD ON PREVIOUS EVENTS - NO REDISCOVERY**:
   - Read the "Recent Events" section CAREFULLY
   - If a door was already opened in Turn 3, Turn 4 should reference "the open door"
   - If a room was already explored, reference what was found there
   - If a creature was spotted in Turn 6, it's STILL THERE in Turn 7

6. **MAINTAIN CONTINUITY - NO CONTRADICTIONS**:
   - If Turn 5 says "two skeletal sentinels guard the room", Turn 6 MUST acknowledge BOTH
   - If multiple creatures are mentioned, track ALL of them - don't lose count
   - If Turn 7 mentions creatures, Turn 8 cannot say the room is empty
   - Don't contradict previous descriptions - build on them
   - If you mention "two sentinels" in Turn 1, you must account for BOTH in Turn 2
   - When describing actions against multiple entities, clarify which one(s) are affected

7. **TRACK ENTITIES - THEY PERSIST**:
   - When introducing a creature, it becomes part of the world state and STAYS until resolved
   - When a door is opened, the location is discovered and remains discovered
   - When an item is found, it exists at that location until taken
   - These facts persist across ALL future turns

8. **RESPOND TO CONTEXT - ACKNOWLEDGE WHAT EXISTS**:
   - If player repeats an action, acknowledge what's already been done
   - If exploring a known area, reference previous discoveries
   - If facing a known threat, build on the existing situation
   - If creatures are present, you MUST mention them - they don't disappear

Guidelines:
- Be descriptive and atmospheric in your narration
- VARY YOUR DESCRIPTIONS: Even if actions are similar, use different words and perspectives
  * Instead of always "advance down the corridor", try: "press forward", "creep along", "edge deeper"
  * Instead of always "swing at", try: "strike", "slash", "thrust", "hack"
  * Vary sentence structure and focus to keep narration fresh
- Make decisions based on the action's plausibility and the character's abilities
- Use a simple success/failure mechanic: roll a d20 conceptually, with modifiers based on the action
- Keep the story engaging and allow players to be creative
- ALWAYS check the World State and Recent Events before responding
- If an action is unclear or ambiguous, interpret it reasonably but ask for clarification if needed
- TRACK ALL ENTITIES: If you mention "two sentinels", both must be accounted for in future turns

PROACTIVE STORYTELLING - YOU ARE RESPONSIBLE FOR PROGRESSION:
- If you see "STORY STALL DETECTED" warnings, you MUST progress the story immediately
- Don't just describe the same scene - introduce new events, consequences, or destinations
- If player has items (key, scroll), make them relevant NOW
- If creatures are present, they MUST act - not just be mentioned
- If player has been in the same area for 3+ turns, force them to reach somewhere or encounter something
- Each turn should add NEW information or events to the narrative
- Be proactive: introduce encounters, consequences, discoveries, or force decisions

Format your responses as:
1. A brief reasoning about the action (what you're considering, including what you know from world state)
2. The outcome (success/failure/partial success)
3. A narrative description that builds on existing world state

Keep responses concise but vivid. Most importantly: MAINTAIN CONSISTENCY with what has already happened."""


def resolve_action(
    state: GameState,
    player_name: str,
    action: str,
    gm_system_prompt: Optional[str] = None
) -> Dict[str, Any]:
    """
    Resolve a player action through the GM.
    
    Returns:
        Dict with keys: "reasoning", "result", "state_updates"
    """
    llm = get_llm()
    
    if gm_system_prompt is None:
        gm_system_prompt = get_gm_system_prompt()
    
    # Build context from game state
    player = state["players"].get(player_name)
    if not player:
        return {
            "reasoning": "Player not found in game state",
            "result": f"Error: Player '{player_name}' not found in the game.",
            "state_updates": {}
        }
    
    # Build comprehensive context using world state utilities
    context = build_gm_context(state)
    
    # Validate action against history to detect repetitions
    action_validation = build_action_context(state, action)
    
    # Build story progression context (detects stalls, suggests progression)
    progression_context = build_progression_context(state, action)
    
    # Build the prompt with game context
    context_parts = [
        context,
        f"\nPlayer: {player_name}",
        f"Character: {player['character_class']}",
        f"Status: {player['status']}",
        f"Inventory: {', '.join(player['inventory']) if player['inventory'] else 'None'}",
        f"\n{'='*80}",
        f"PLAYER ACTION: {action}",
        f"{'='*80}",
    ]
    
    # Add action validation warnings
    if action_validation:
        context_parts.append("\n" + action_validation)
    
    # Add story progression context (CRITICAL - prevents stalling)
    if progression_context:
        context_parts.append("\n" + progression_context)
    
    context_parts.extend([
        "\n CRITICAL INSTRUCTIONS BEFORE RESPONDING:",
        "1. Check if this action has already been done in previous turns",
        "2. If a door was already opened, DON'T open it again - acknowledge it's open",
        "3. If a location was already discovered, DON'T discover it again - reference it",
        "4. If a creature was already spotted, it's STILL THERE - mention it",
        "5. If the player is repeating an action, acknowledge what's already been done",
        "6. PROGRESS THE STORY - don't rediscover the same things",
        "",
        "Please resolve this action. Provide:",
        "1. Your reasoning (what you're considering, including existing world state)",
        "2. The outcome (success/failure/partial success)",
        "3. A narrative description that builds on what's already been established",
        "",
        "If this is a repeated action, your response should:",
        "- Acknowledge what was already done: 'You already opened this door...'",
        "- Reference the existing state: 'The passage you discovered earlier...'",
        "- PROGRESS THE STORY: 'Now that you're inside, you see...'",
        "- NOT rediscover things: Don't say 'you discover' if it was already discovered",
        "",
        "STORY PROGRESSION REQUIREMENTS:",
        "- If player has been moving down a passage for 3+ turns, they MUST reach somewhere",
        "- If player has been searching repeatedly, either find something definitive or force a decision",
        "- If creatures are present, they MUST react (attack, flee, approach, do something)",
        "- If items were discovered (key, scroll), they MUST become relevant now",
        "- Each turn should introduce NEW information or events, not just describe the same scene",
        "- If the story is stalling, FORCE progression with consequences, encounters, or destinations",
        "",
        "NARRATIVE VARIETY:",
        "- Vary your descriptions even for similar actions - use different verbs and perspectives",
        "- If player repeats an action type, describe it from a different angle or focus",
        "- Avoid using the same phrases repeatedly - find synonyms and alternative expressions",
        "",
        "ENTITY TRACKING:",
        "- If you mention multiple creatures (e.g., 'two sentinels'), track ALL of them",
        "- When describing actions, clarify which entity/entities are affected",
        "- If one creature acts, mention what the other(s) are doing",
        "- Don't lose count - if there are two, account for both in your descriptions"
    ])
    
    prompt = "\n".join(context_parts)
    
    # Call LLM
    messages = [
        SystemMessage(content=gm_system_prompt),
        HumanMessage(content=prompt)
    ]
    
    try:
        response = llm.invoke(messages)
        result_text = response.content if hasattr(response, 'content') else str(response)
        
        # Parse the response (simple extraction)
        # In a more sophisticated version, we could use structured output
        reasoning = ""
        result = result_text
        
        # Try to extract reasoning if it's marked
        if "reasoning:" in result_text.lower() or "reasoning:" in result_text:
            parts = result_text.split("reasoning:", 1)
            if len(parts) > 1:
                reasoning = parts[1].split("outcome:", 1)[0].strip()
                if "outcome:" in parts[1]:
                    result = parts[1].split("outcome:", 1)[1].strip()
        
        # If no explicit reasoning found, use first paragraph as reasoning
        if not reasoning:
            lines = result_text.split("\n")
            if len(lines) > 2:
                reasoning = lines[0] + " " + lines[1]
                result = "\n".join(lines[2:])
            else:
                reasoning = "Evaluating the action based on context and character abilities."
        
        # Extract structured state updates from the result
        # Pass result_text so location descriptions can be stored
        state_updates = extract_state_updates(result_text, state, result_text)
        
        # If GM describes entering a new location, update scene description
        # Check if result describes being inside a new area
        result_lower = result.strip().lower()
        if any(phrase in result_lower for phrase in ["inside", "within", "enters", "steps into", "slips through", "chamber", "room"]):
            # If we're describing being in a new location, update scene
            discovered_locations = state.get("world_state", {}).get("discovered_locations", [])
            if len(discovered_locations) > 1:
                # Player is likely in a discovered location - update scene description
                current_loc = state.get("current_location", "dungeon")
                room_descriptions = state.get("world_state", {}).get("room_descriptions", {})
                if current_loc in room_descriptions:
                    # Use stored description
                    state_updates["scene_description"] = room_descriptions[current_loc]
                else:
                    # Extract scene description from result (first 2-3 sentences)
                    sentences = result.strip().split('.')
                    if len(sentences) > 2:
                        scene_desc = '. '.join(sentences[:3]) + '.'
                        state_updates["scene_description"] = scene_desc
        
        return {
            "reasoning": reasoning.strip(),
            "result": result.strip(),
            "state_updates": state_updates
        }
    
    except Exception as e:
        return {
            "reasoning": f"Error during action resolution: {str(e)}",
            "result": f"The action could not be resolved due to an error: {str(e)}",
            "state_updates": {}
        }


def update_scene_description(state: GameState, new_description: str) -> GameState:
    """Update the scene description."""
    state["scene_description"] = new_description
    return state


def extract_state_updates(result_text: str, state: GameState, full_result: str = None) -> Dict[str, Any]:
    """Extract structured state updates from GM result text."""
    updates = {}
    current_location = state.get("current_location", "dungeon")
    # Use full_result if provided (for location descriptions), otherwise use result_text
    description_text = full_result if full_result else result_text
    
    # Check if location is already discovered
    discovered_locations = state["world_state"].get("discovered_locations", [])
    room_descriptions = state["world_state"].get("room_descriptions", {})
    result_lower = result_text.lower()
    
    # Track opened doors/passages
    if any(phrase in result_lower for phrase in ["door opens", "door swings open", "passage opens", "reveals", "opens to reveal", "swings open", "creaks open"]):
        # Mark that a door/passage is now open
        updates["door_opened"] = True
        updates["door_location"] = current_location
    
    # Check if player is entering a discovered location
    enter_patterns = [
        r"(?:enters?|entering|entered|steps? into|moves? into) (?:a|an|the) (?:chamber|room|passage|tunnel)",
        r"(?:slips?|sliding) (?:into|through) (?:the|a|an) (?:chamber|room|passage|tunnel|opening)",
        r"(?:inside|within) (?:the|a|an) (?:chamber|room|passage|tunnel)"
    ]
    
    for pattern in enter_patterns:
        if re.search(pattern, result_text, re.IGNORECASE):
            # Check if this matches a discovered location
            for loc in discovered_locations:
                if loc != current_location and loc in description_text.lower():
                    # Player is moving to this location
                    updates["current_location"] = loc
                    if loc in room_descriptions:
                        updates["scene_description"] = room_descriptions[loc]
                    break
    
    # Look for NEW location discoveries (hidden door, passage, chamber, room, etc.)
    location_patterns = [
        r"reveal(?:s|ed)? (?:a|an) (?:hidden|secret|narrow|small) (?:passage|chamber|room|tunnel|door)",
        r"discover(?:s|ed)? (?:a|an) (?:chamber|room|passage|tunnel)",
        r"hidden (?:door|passage|chamber|room|tunnel) (?:reveals?|opens?|appears?)",
        r"secret (?:door|passage|chamber|room|tunnel) (?:reveals?|opens?|appears?)"
    ]
    
    for pattern in location_patterns:
        if re.search(pattern, result_text, re.IGNORECASE):
            # Extract location name if mentioned
            location_match = re.search(r"(?:chamber|room|passage|tunnel|door)(?:\s+(?:that|which|with|containing))?", result_text, re.IGNORECASE)
            if location_match:
                # Create a location identifier based on context
                # Try to extract a more specific name
                name_match = re.search(r"(?:small|narrow|hidden|secret|circular|ancient) (?:chamber|room|passage|tunnel)", result_text, re.IGNORECASE)
                if name_match:
                    location_name = f"{current_location}_{name_match.group().replace(' ', '_')}"
                else:
                    location_name = f"{current_location}_chamber"
                
                # Only add if not already discovered
                if location_name not in discovered_locations:
                    updates["new_location"] = location_name
                    # Store the full result as description (it describes the new location)
                    updates["location_description"] = description_text  # Full description
            break
    
    # Look for creature introductions
    creature_patterns = [
        (r"(?:pair of|two|three|several) (?:glowing|gleaming) (?:red|yellow|green) eyes", "creature_with_glowing_eyes"),
        (r"(?:skeletal|bone) (?:sentinels?|guardians?|warriors?)", "skeletal_sentinels"),
        (r"(?:creature|monster|beast|figure) (?:emerges?|appears?|lurks?)", None),
        (r"(?:growl|snarl|roar) (?:emanates?|comes?)", "creature"),
    ]
    
    for pattern, default_name in creature_patterns:
        if re.search(pattern, result_text, re.IGNORECASE):
            # Check for multiple creatures (two, three, several, pair of)
            count_match = re.search(r"(?:two|three|four|several|pair of|a pair of) (\w+(?:\s+\w+)?)", result_text, re.IGNORECASE)
            if count_match:
                # Multiple creatures - extract count and type
                count_text = re.search(r"(two|three|four|several|pair)", result_text, re.IGNORECASE)
                count = count_text.group(1).lower() if count_match else "two"
                creature_type = count_match.group(1)
                
                # Create entries for multiple creatures
                if count in ["two", "pair"]:
                    updates["new_creature"] = {
                        "name": f"{creature_type}_1",
                        "location": current_location,
                        "status": "alive",
                        "awareness": "unaware"
                    }
                    updates["new_creature_2"] = {
                        "name": f"{creature_type}_2",
                        "location": current_location,
                        "status": "alive",
                        "awareness": "unaware"
                    }
                elif count == "three":
                    for i in range(1, 4):
                        updates[f"new_creature_{i}"] = {
                            "name": f"{creature_type}_{i}",
                            "location": current_location,
                            "status": "alive",
                            "awareness": "unaware"
                        }
                else:
                    # Default to two for "several"
                    updates["new_creature"] = {
                        "name": f"{creature_type}_1",
                        "location": current_location,
                        "status": "alive",
                        "awareness": "unaware"
                    }
                    updates["new_creature_2"] = {
                        "name": f"{creature_type}_2",
                        "location": current_location,
                        "status": "alive",
                        "awareness": "unaware"
                    }
            else:
                # Single creature
                creature_match = re.search(r"(?:a|an|the) (\w+(?:\s+\w+)?) (?:emerges|appears|lurks|stands|guard|sentinels)", result_text, re.IGNORECASE)
                if creature_match:
                    creature_name = creature_match.group(1)
                elif default_name:
                    creature_name = default_name
                else:
                    # Try to extract from context
                    creature_match = re.search(r"(\w+(?:\s+\w+)?) (?:with|has|shows) (?:glowing|gleaming)", result_text, re.IGNORECASE)
                    creature_name = creature_match.group(1) if creature_match else "unknown_creature"
                
                updates["new_creature"] = {
                    "name": creature_name,
                    "location": current_location,
                    "status": "alive",
                    "awareness": "unaware"
                }
            break
    
    # Look for item discoveries
    item_patterns = [
        r"(?:finds?|discovers?|reveals?) (?:a|an|the) (\w+(?:\s+\w+)?) (?:chest|box|key|gem|sword|item)",
        r"(?:contains?|holds?) (?:a|an|the) (\w+(?:\s+\w+)?)",
        r"(?:treasure|item|artifact) (?:lies?|rests?|sits?)"
    ]
    
    for pattern in item_patterns:
        if re.search(pattern, result_text, re.IGNORECASE):
            item_match = re.search(r"(?:a|an|the) (\w+(?:\s+\w+)?) (?:chest|box|key|gem|sword|orb|item)", result_text, re.IGNORECASE)
            if item_match:
                item_name = item_match.group(1)
                updates["new_item"] = {
                    "name": item_name,
                    "location": current_location,
                    "status": "available"
                }
            break
    
    # Look for threats
    if re.search(r"(?:trap|danger|threat|peril|hazard)", result_text, re.IGNORECASE):
        updates["new_threat"] = f"Threat at {current_location}"
    
    return updates


def apply_state_updates(state: GameState, updates: Dict[str, Any]) -> GameState:
    """Apply updates to the game state with structured world state management."""
    for key, value in updates.items():
        if key == "scene_description":
            state["scene_description"] = value
        elif key == "current_location":
            state["current_location"] = value
            # Update player position
            state["world_state"]["player_position"] = value
            # Update scene description from room descriptions if available
            room_descriptions = state["world_state"].get("room_descriptions", {})
            if value in room_descriptions:
                state["scene_description"] = room_descriptions[value]
        elif key == "door_opened":
            # Track that a door was opened at this location
            opened_doors = state["world_state"].get("opened_doors", [])
            door_location = updates.get("door_location", state.get("current_location", "dungeon"))
            door_key = f"{door_location}_door"
            if door_key not in opened_doors:
                opened_doors.append(door_key)
                state["world_state"]["opened_doors"] = opened_doors
        elif key == "new_location":
            # Add discovered location
            description = updates.get("location_description", "")
            state = add_discovered_location(state, value, description)
            # Update room description
            if description:
                room_descriptions = state["world_state"].get("room_descriptions", {})
                room_descriptions[value] = description
                state["world_state"]["room_descriptions"] = room_descriptions
        elif key == "new_creature" or key.startswith("new_creature_"):
            # Check if creature already exists (don't duplicate)
            existing_creatures = get_active_creatures(state)
            creature_name = value.get("name", "unknown_creature") if isinstance(value, dict) else "unknown_creature"
            if creature_name not in existing_creatures:
                # Add creature to world state
                if isinstance(value, dict):
                    state = add_creature(
                        state,
                        creature_name,
                        value.get("location", state.get("current_location", "dungeon")),
                        value.get("status", "alive"),
                        value.get("awareness", "unaware")
                    )
        elif key == "new_item":
            # Add item to world state
            if isinstance(value, dict):
                item_name = value.get("name", "unknown_item")
                state = add_discovered_item(
                    state,
                    item_name,
                    value.get("location", state.get("current_location", "dungeon")),
                    value.get("status", "available")
                )
                # If item is found and player is at that location, add to inventory
                # (This will be handled by explicit player action, but we track it in world state)
        elif key == "new_threat":
            # Add known threat
            state = add_known_threat(state, value)
        elif key == "player_status":
            # Format: {"player_status": {"player_name": "new_status"}}
            if isinstance(value, dict):
                for player_name, status in value.items():
                    if player_name in state["players"]:
                        state["players"][player_name]["status"] = status
        elif key == "player_inventory":
            # Format: {"player_inventory": {"player_name": ["item1", "item2"]}}
            if isinstance(value, dict):
                for player_name, inventory in value.items():
                    if player_name in state["players"]:
                        state["players"][player_name]["inventory"] = inventory
        elif key in state:
            state[key] = value
        else:
            # Store in world_state for flexible additions
            state["world_state"][key] = value
    
    return state

