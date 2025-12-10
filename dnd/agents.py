from datetime import datetime
import re
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from .state import GameState
from .logger import SessionLogger
from .dice import roll_d20, ability_check
from .memory import MemoryManager
from .context_manager import ContextManager


class GMAgent:
    """Game Master agent - narrates scenes and resolves actions"""

    def __init__(self, model_name: str = "llama-3.1-8b-instant", temperature: float = 0.6):
        self.llm = ChatGroq(model=model_name, temperature=temperature)
        self.logger = SessionLogger()

    def __call__(self, state: GameState) -> dict:
        """Process player action and determine outcome"""

        # Load memory system
        memory = MemoryManager.from_dict(state.get('memory', {}))
        turn = state.get('turn_count', 0)
        
        # Extract facts from current action before processing
        self._extract_facts_from_action(state, memory, turn)
        
        # Determine encounter type and use RNG
        encounter_type = self._determine_encounter_type(state)
        dice_roll = roll_d20()
        
        # Build GM prompt with full context including memory and RNG
        gm_prompt = self._build_prompt(state, encounter_type, dice_roll, memory)

        # Get GM's response
        messages = [SystemMessage(content=gm_prompt)]
        response = self.llm.invoke(messages)
        action_result = response.content

        # Parse outcome and update state (HP, clues, encounters, memory)
        state_updates = self._parse_and_update_state(state, action_result, encounter_type, dice_roll, memory, turn)

        # Log the GM's decision
        self._log_decision(state, action_result, encounter_type, dice_roll)

        return {
            "action_result": action_result,
            "messages": [AIMessage(content=f"GM: {action_result}", name="GameMaster")],
            **state_updates
        }

    def _determine_encounter_type(self, state: GameState) -> str:
        """Determine what type of encounter this should be based on recent history"""
        recent = state.get('recent_encounters', [])
        action = state['current_action'].lower()
        
        # Check for clues that should be followed up
        clues = state.get('environmental_clues', [])
        if clues and any(clue.lower() in action for clue in clues):
            return "discovery"
        
        # Determine type from action keywords
        if any(word in action for word in ['attack', 'fight', 'strike', 'combat', 'battle']):
            return "combat"
        elif any(word in action for word in ['search', 'examine', 'investigate', 'look', 'find']):
            return "discovery"
        elif any(word in action for word in ['talk', 'speak', 'negotiate', 'persuade', 'convince']):
            return "social"
        elif any(word in action for word in ['trap', 'disarm', 'trigger', 'pressure plate']):
            # Avoid too many traps - only if it's been a while
            if recent.count('trap') < len(recent) / 3:
                return "trap"
            else:
                return "discovery"  # Convert to discovery instead
        else:
            # Vary based on recent encounters
            if not recent:
                return "discovery"
            elif recent[-1] == "trap" and recent.count("trap") >= 2:
                return "combat"  # Switch to combat after too many traps
            elif recent[-1] == "combat":
                return "discovery"  # Alternate after combat
            else:
                return "discovery"

    def _extract_facts_from_action(self, state: GameState, memory: MemoryManager, turn: int):
        """Extract facts from player action (e.g., items mentioned)"""
        action = state.get('current_action', '').lower()
        
        # Check for item mentions
        item_keywords = ['key', 'potion', 'sword', 'shield', 'gem', 'coin', 'scroll', 'book', 'ring', 'amulet']
        for keyword in item_keywords:
            if keyword in action:
                # Check if player is trying to use an item
                if any(word in action for word in ['use', 'drink', 'consume', 'apply']):
                    # Item usage will be handled in outcome parsing
                    pass
                # Check if player is finding/acquiring an item
                elif any(word in action for word in ['find', 'pick', 'take', 'grab', 'acquire', 'get', 'discover']):
                    # Will be extracted from outcome
                    pass
    
    def _build_prompt(self, state: GameState, encounter_type: str, dice_roll: int, memory: MemoryManager) -> str:
        """Construct the GM's decision-making prompt with explicit ruling trace"""
        char = state['player_character']
        recent_encounters = state.get('recent_encounters', [])
        clues = state.get('environmental_clues', [])
        
        # Build recent action history for narrative consistency
        recent_history = ""
        messages = state.get('messages', [])
        if len(messages) >= 4:
            # Get last 2 player-GM cycles for context
            recent_msgs = messages[-4:]
            recent_history = "\n RECENT EVENTS (for narrative consistency):\n"
            for i in range(0, len(recent_msgs), 2):
                if i+1 < len(recent_msgs):
                    player_action = recent_msgs[i].content if hasattr(recent_msgs[i], 'content') else str(recent_msgs[i])
                    gm_result = recent_msgs[i+1].content if hasattr(recent_msgs[i+1], 'content') else str(recent_msgs[i+1])
                    recent_history += f"- {player_action[:60]}... → {gm_result[:60]}...\n"
        
        # Build encounter diversity warning
        diversity_note = ""
        if len(recent_encounters) >= 2:
            last_two = recent_encounters[-2:]
            if last_two[0] == last_two[1]:
                diversity_note = f"\n IMPORTANT: The last encounter was also '{last_two[0]}'. Vary the gameplay - try {encounter_type} with different elements, or switch to a different encounter type entirely."
        
        # Build clues reminder
        clues_note = ""
        if clues:
            clues_note = f"\n🔍 UNEXPLORED CLUES: {', '.join(clues[:3])}. Consider incorporating or resolving these in your response if relevant."
        
        # Build RNG context with STRICT enforcement
        rng_note = f"\n🎲 DICE ROLL: {dice_roll} (d20) - MANDATORY OUTCOME RULES:\n"
        if dice_roll <= 5:
            rng_note += f" ROLL {dice_roll}: MANDATORY FAILURE/COMPLICATION. Player MUST fail, take damage (3-6 HP), or face negative consequences. NO favorable outcomes allowed.\n"
        elif dice_roll <= 10:
            rng_note += f"ROLL {dice_roll}: PARTIAL SUCCESS. Player succeeds but with cost/complication. Minor damage (1-3 HP) possible.\n"
        elif dice_roll <= 15:
            rng_note += f"✓ ROLL {dice_roll}: SUCCESS. Player achieves goal with minor benefit. Minimal or no damage.\n"
        else:
            rng_note += f"✓✓ ROLL {dice_roll}: EXCELLENT SUCCESS. Great outcome, bonus benefit. NO damage, possible bonus.\n"
        rng_note += f"\nCRITICAL: The outcome MUST match the dice roll. Roll {dice_roll} = {('FAILURE' if dice_roll <= 5 else 'PARTIAL SUCCESS' if dice_roll <= 10 else 'SUCCESS' if dice_roll <= 15 else 'EXCELLENT SUCCESS')}. Do not give favorable results on low rolls."
        
        # Track recent phrases to avoid repetition
        recent_phrases = []
        if len(messages) >= 6:
            recent_text = " ".join([m.content if hasattr(m, 'content') else str(m) for m in messages[-6:]])
            phrases_to_check = ['hidden power', 'blue gem', 'wind grows colder', 'ancient', 'mysterious', 'darkness']
            for phrase in phrases_to_check:
                if phrase.lower() in recent_text.lower():
                    count = recent_text.lower().count(phrase.lower())
                    if count >= 2:
                        recent_phrases.append(phrase)
        
        repetition_warning = ""
        if recent_phrases:
            repetition_warning = f"\n REPETITION WARNING: These phrases appeared recently: {', '.join(recent_phrases)}. Use different descriptions and avoid repeating these exact words/phrases."
        
        # Build memory summary
        turn = state.get('turn_count', 0)
        memory_summary = memory.get_memory_summary(turn)
        
        # Get HP from memory if available (more reliable)
        memory_hp = memory.get_fact("current_hp")
        if memory_hp is not None:
            display_hp = memory_hp
        else:
            display_hp = char.get('hp', char.get('max_hp', 20))
        
        memory_note = f"\nLONG-TERM MEMORY:\n{memory_summary}\n\n"
        memory_note += f" CRITICAL MEMORY RULES:\n"
        memory_note += f"- Current HP is {display_hp}/{char.get('max_hp', 20)}. This is the ACTUAL HP - use this number.\n"
        memory_note += f"- If an item is listed as LOST/DESTROYED, it's gone forever. Don't bring it back.\n"
        memory_note += f"- If player needs an item, check inventory above. If not listed, they don't have it.\n"

        # Challenge handling
        action_text = state.get('current_action', '').lower()
        is_challenge = any(k in action_text for k in ["challenge", "contest", "appeal", "reconsider"])
        last_ruling = memory.get_fact("last_ruling")
        challenge_note = ""
        if is_challenge and last_ruling:
            challenge_note = f"\nThe player is CHALLENGING the previous ruling.\nPrevious ruling: {last_ruling}\nYou must defend or revise the ruling with explicit reasoning that considers new facts/items (e.g., Climbing Gloves)."

        # Structured ruling format
        ruling_protocol = """
Respond with a structured ruling:
SITUATION: Briefly restate the player's action and context.
RELEVANT_FACTS: Bullet list of facts you used (HP, items like Climbing Gloves, abilities, clues, scene conditions).
REASONING: 2-4 bullet chain-of-thought steps showing how the facts and dice roll led to the outcome.
OUTCOME: Final narrated outcome (success/partial/failure) + consequences (HP changes, items used)."""

        # Build encounter type guidance
        encounter_guidance = {
            "combat": "Create an ENEMY ENCOUNTER. Include: enemy description, combat mechanics, HP damage (1-6 damage), and tactical choices.",
            "discovery": "Create a DISCOVERY. Include: interesting finds (items, lore, secrets), environmental details, and new information about the dungeon.",
            "trap": "Create a TRAP or HAZARD. Include: trap description, skill check difficulty, consequences (HP damage if failed: 1-4), and ways to avoid/disarm.",
            "social": "Create a SOCIAL ENCOUNTER. Include: NPC interaction, dialogue, negotiation, or information exchange."
        }

        return f"""You are the Game Master of a D&D game. 

Current Scene: {state['scene_description']}
{recent_history}
{memory_note}
Player Character:
- Name: {char['name']}
- Class: {char['class']}
- HP: {display_hp}/{char.get('max_hp', 20)} ⚠️ THIS IS THE ACTUAL HP - DO NOT CHANGE UNLESS DAMAGE/HEALING OCCURS
- Inventory: {', '.join(char.get('inventory', []))}

The player wants to: {state['current_action']}

ENCOUNTER TYPE: {encounter_type.upper()}
{encounter_guidance.get(encounter_type, "Create an engaging encounter.")}
{diversity_note}
{clues_note}
{repetition_warning}
{rng_note}
{challenge_note}

CRITICAL RULES:
1) RESPECT CONTINUITY: Use memory/state as truth. Do not undo prior outcomes. If the wall was climbed, don’t describe climbing it again unless the player says so. Keep scene progression; do not reset locations.
2) NO INVENTED FACTS/ITEMS: Only use what the player said, what was previously established, or what a search/loot action reasonably reveals. Do NOT spawn random gloves/oil/loot unless the player explicitly searched/looted.
3) USE THE DICE TO MODIFY THE DECLARED ACTION (NOT to add new actions). Outcome must be the result (success/partial/failure) of the player’s declared action.
4) WORLD CONSISTENCY: If an item wasn’t picked up, don’t break or use it later. If a clue wasn’t found, don’t reference it. Keep HP/inventory from memory.
5) OUTCOME FITS ACTION + ROLL + STATE: Example: “I climb the wall” with roll 13 ⇒ successful climb (maybe small bonus), no extra items unless the player searched.
6) STRICTLY FOLLOW DICE ROLL: The dice roll ({dice_roll}) controls outcome quality. Low = bad, mid = partial, high = good. Never give a favorable result on a low roll.
7) HP TRACKING: Current HP is {display_hp}/{char.get('max_hp', 20)} from memory. Change HP only on explicit damage/healing.
8) AVOID REPETITION: Keep descriptions fresh.

{ruling_protocol}

Keep the OUTCOME vivid but concise (3-5 sentences)."""

    def _parse_and_update_state(self, state: GameState, outcome: str, encounter_type: str, dice_roll: int, memory: MemoryManager, turn: int) -> dict:
        """Parse the outcome and determine state updates (HP, clues, etc.)"""
        from .hp_tracker import read_hp_from_memory, validate_hp, sync_hp_to_memory
        
        # PRINCIPLE: Read early (before operations)
        # Get current HP from memory first (source of truth)
        current_hp = read_hp_from_memory(memory)
        char = state['player_character'].copy()
        max_hp = char.get('max_hp', 20)
        
        # If memory doesn't have HP, use state as fallback
        if current_hp is None:
            current_hp = char.get('hp', max_hp)
            # Validate and store in memory
            current_hp = validate_hp(current_hp, max_hp)
            sync_hp_to_memory(memory, current_hp, max_hp, turn)
        
        # Validate current HP
        current_hp = validate_hp(current_hp, max_hp)
        
        scene = state['scene_description']
        clues = state.get('environmental_clues', []).copy()
        recent = state.get('recent_encounters', []).copy()
        hp_change = 0
        outcome_lower = outcome.lower()
        
        # FIRST: Try to parse HP directly from LLM output (e.g., "lose 2 HP → 16/20")
        hp_patterns = [
            r'lose\s+(\d+)\s+hp.*?(\d+)/(\d+)',  # "lose 2 HP → 16/20"
            r'(\d+)/(\d+)\s+hp',  # "16/20 HP"
            r'hp.*?(\d+)/(\d+)',  # "HP: 16/20"
            r'→\s*(\d+)/(\d+)',  # "→ 16/20"
        ]
        
        parsed_hp = None
        for pattern in hp_patterns:
            match = re.search(pattern, outcome_lower)
            if match:
                if len(match.groups()) == 3:  # lose X HP → Y/Z
                    parsed_hp = int(match.group(2))
                    max_hp = int(match.group(3))
                elif len(match.groups()) == 2:  # Y/Z
                    parsed_hp = int(match.group(1))
                    max_hp = int(match.group(2))
                break
        
        # If we parsed HP from output, use it
        if parsed_hp is not None:
            hp_change = parsed_hp - current_hp
            new_hp = parsed_hp
        else:
            # Fallback: Calculate HP change based on encounter type and dice roll
            damage_keywords = ['hit', 'strike', 'damage', 'wound', 'injure', 'hurt', 'bleed', 'pain', 'sting', 'cut', 'slash', 'lose', 'takes damage', 'hp reduced']
            healing_keywords = ['heal', 'restore', 'recover', 'regain', 'potion', 'healing', 'hp increased', 'hp restored']
            
            # Check for healing first
            if any(word in outcome_lower for word in healing_keywords):
                # Healing: 1-6 based on dice roll (higher roll = more healing)
                if dice_roll >= 10:  # Only heal on decent rolls
                    hp_change = min(6, max(1, dice_roll // 3))  # 1-6 healing
            
            # Then check for damage - ALWAYS calculate for combat/traps
            elif encounter_type == "combat":
                # Combat: ALWAYS apply damage based on dice roll (unless explicitly avoided)
                if dice_roll <= 5:
                    hp_change = -max(3, min(6, 6 - dice_roll))  # 3-6 damage for low rolls
                elif dice_roll <= 10:
                    hp_change = -max(1, min(3, 3 - (dice_roll - 5) // 2))  # 1-3 damage
                elif dice_roll <= 15:
                    hp_change = -1  # Light damage
                else:
                    # High roll - check if damage keywords present
                    if any(word in outcome_lower for word in damage_keywords):
                        hp_change = 0  # High roll = avoided damage
                    else:
                        hp_change = 0  # No damage
            elif encounter_type == "trap":
                # Trap: ALWAYS apply damage if failed
                if dice_roll < 10:  # Failed trap check
                    hp_change = -max(1, min(4, 4 - dice_roll // 3))  # 1-4 damage
                else:
                    hp_change = 0  # Successfully avoided
            
            # If no HP change was determined above, enforce failure damage on very low rolls
            if hp_change == 0 and dice_roll <= 5:
                # Mandatory failure/complication: apply 3-6 damage scaled by how low the roll is
                hp_change = -max(3, min(6, 6 - dice_roll))
            # Calculate new HP
            new_hp = current_hp + hp_change
        
        # PRINCIPLE: Validate always (bounds checking)
        new_hp = validate_hp(new_hp, max_hp)
        
        # PRINCIPLE: Explicit updates (never rely on implicit merges)
        # Store HP in memory (source of truth) FIRST
        sync_hp_to_memory(memory, new_hp, max_hp, turn)
        
        # Then update character dict
        char['hp'] = new_hp
        
        # Log HP change for debugging
        if hp_change < 0:
            memory.add_event("hp_damage", f"Lost {abs(hp_change)} HP ({current_hp} → {new_hp}/{max_hp})", turn)
        elif hp_change > 0:
            memory.add_event("hp_healing", f"Gained {hp_change} HP ({current_hp} → {new_hp}/{max_hp})", turn)
        else:
            memory.add_event("hp_no_change", f"HP unchanged: {new_hp}/{max_hp}", turn)
        
        # Extract new clues from outcome
        clue_keywords = ['footprint', 'sound', 'mark', 'sign', 'trace', 'evidence', 'clue', 'hint']
        for keyword in clue_keywords:
            if keyword in outcome_lower and keyword not in [c.lower() for c in clues]:
                # Extract the clue phrase
                idx = outcome_lower.find(keyword)
                clue_phrase = outcome[idx:idx+50] if idx >= 0 else keyword
                if clue_phrase not in clues:
                    clues.append(clue_phrase[:30])
        
        # Update recent encounters (keep last 5)
        recent.append(encounter_type)
        if len(recent) > 5:
            recent = recent[-5:]
        
        # Extract items and facts from outcome
        self._extract_items_and_facts(outcome, outcome_lower, memory, turn, state.get('current_action', ''))
        
        # Update scene description to reflect narrative changes
        # CRITICAL: Never reset scene to "entering dungeon" - always progress forward
        new_scene = state['scene_description']
        outcome_lower = outcome.lower()
        
        # Check for scene reset phrases - PREVENT these STRICTLY
        reset_phrases = [
            'step into the dungeon', 'enter the dungeon', 'you step into', 'you enter', 
            'walking into the dungeon', 'you walk into', 'stepping into', 'entering the',
            'you find yourself at the entrance', 'back at the entrance', 'return to the entrance'
        ]
        if any(phrase in outcome_lower for phrase in reset_phrases):
            # Don't update scene if it's a reset - keep current scene
            # Also log this as a potential issue
            memory.add_event("scene_reset_prevented", f"Prevented scene reset at turn {turn}", turn)
            pass
        else:
            # Only update for genuine location progression
            location_keywords = ['chamber', 'hall', 'room', 'corridor', 'passage', 'tunnel', 'shrine', 'temple']
            new_location_phrases = ['entering a new', 'you find yourself in a', 'arrive at a', 'discover a', 'reach a']
            
            if any(phrase in outcome_lower for phrase in new_location_phrases) and any(keyword in outcome_lower for keyword in location_keywords):
                # Extract the new location description
                scene_update = outcome[:200] if len(outcome) > 50 else outcome
                # Append to current scene, don't replace
                new_scene = f"{state['scene_description']}\n\n{scene_update}"
            elif any(keyword in outcome_lower for keyword in ['door', 'passage', 'corridor']) and 'new' in outcome_lower:
                # Minor scene update for new passages
                scene_update = outcome[:100]
                if len(state['scene_description']) < 300:
                    new_scene = f"{state['scene_description']}\n\n{scene_update}"
        
        # Sync inventory from memory to character
        inventory_from_memory = memory.get_fact("inventory") or []
        if inventory_from_memory:
            char['inventory'] = inventory_from_memory.copy()
        
        # Log last ruling for future challenges
        memory.add_fact("last_ruling", outcome, turn)
        
        # PRINCIPLE: Explicit updates (never rely on implicit merges)
        # Ensure HP is ALWAYS explicitly set in return dict
        return {
            "player_character": {
                **char,
                "hp": new_hp,  # Explicitly set HP (validated and synced to memory)
                "max_hp": max_hp  # Explicitly set max_hp
            },
            "recent_encounters": recent,
            "environmental_clues": clues[:5],  # Keep max 5 clues
            "scene_description": new_scene,  # Keep current scene (LLM updates via narrative)
            "memory": memory.to_dict()  # Save updated memory
        }
    
    def _extract_items_and_facts(self, outcome: str, outcome_lower: str, memory: MemoryManager, turn: int, action: str):
        """Extract items and important facts from outcome"""
        action_lower = action.lower()
        
        # Item patterns to detect
        item_patterns = {
            'key': ['key', 'brass key', 'iron key', 'golden key', 'silver key'],
            'potion': ['potion', 'healing potion', 'health potion', 'potion of healing'],
            'weapon': ['sword', 'dagger', 'axe', 'mace', 'staff'],
            'armor': ['armor', 'shield', 'helmet', 'gauntlets'],
            'treasure': ['gem', 'coin', 'gold', 'jewel', 'treasure', 'blue gem'],
            'scroll': ['scroll', 'spell scroll'],
            'book': ['book', 'tome', 'grimoire']
        }
        
        # Check for item LOSS/DESTRUCTION (CRITICAL: track this to prevent contradictions)
        # Guard: only consider sentences that mention BOTH a loss word AND the item pattern to avoid false positives (e.g., "drop to 15 HP").
        loss_words = ['lose', 'lost', 'drop', 'dropped', 'destroyed', 'shattered', 'broken', 'crushed']
        sentences = re.split(r'[.;\n]', outcome_lower)
        for sent in sentences:
            if not any(word in sent for word in loss_words):
                continue
            for item_type, patterns in item_patterns.items():
                for pattern in patterns:
                    if pattern in sent:
                        # Item was lost/destroyed - remove from inventory and mark as lost
                        inventory = memory.get_fact("inventory") or []
                        for item in inventory[:]:  # Copy list to avoid modification during iteration
                            if pattern in item.lower():
                                memory.remove_item(item, turn)
                                # Mark as permanently lost - use normalized key
                                item_key_normalized = item.lower().replace(' ', '_').replace('-', '_')
                                memory.add_fact(f"item_lost_{item_key_normalized}", True, turn)
                                # Also add pattern-based key for broader matching
                                pattern_key = pattern.replace(' ', '_')
                                memory.add_fact(f"item_lost_{pattern_key}", True, turn)
                                memory.add_event("item_lost", f"Lost/destroyed {item} (permanently)", turn)
                                break
        
        # Check for item acquisition
        acquisition_words = ['find', 'discover', 'pick up', 'take', 'grab', 'acquire', 'obtain', 'get', 'receive']
        if any(word in outcome_lower for word in acquisition_words):
            for item_type, patterns in item_patterns.items():
                for pattern in patterns:
                    if pattern in outcome_lower:
                        # Extract the full item name first
                        words = outcome.split()
                        item_name = None
                        for i, word in enumerate(words):
                            if pattern in word.lower():
                                # Get surrounding words for full name
                                start = max(0, i-1)
                                end = min(len(words), i+2)
                                item_name = ' '.join(words[start:end])
                                # Clean up item name
                                item_name = item_name.strip('.,!?;:"()[]')
                                break
                        
                        if item_name and len(item_name) > 2:
                            # Check if this EXACT item was previously lost
                            item_key_lower = item_name.lower().replace(' ', '_')
                            item_key = f"item_lost_{item_key_lower}"
                            
                            # Also check all lost item facts to see if any match
                            is_lost = False
                            for fact_key, fact_data in memory.facts.items():
                                if fact_key.startswith("item_lost_") and fact_data.get("value") is True:
                                    # Extract item name from key
                                    lost_item_name = fact_key.replace("item_lost_", "").replace("_", " ")
                                    # Check if patterns match
                                    if pattern in lost_item_name.lower() or pattern in item_name.lower():
                                        is_lost = True
                                        break
                            
                            if is_lost or memory.get_fact(item_key):
                                # Item was lost, don't add it back - log this
                                memory.add_event("item_contradiction_prevented", f"Prevented re-adding lost item: {item_name}", turn)
                                continue
                            
                            # Check if already in inventory
                            inventory = memory.get_fact("inventory") or []
                            if item_name not in inventory:
                                memory.add_item(item_name, turn)
                                memory.add_event("item_found", f"Found {item_name}", turn)
        
        # Check for item usage
        usage_words = ['use', 'drink', 'consume', 'apply', 'activate', 'unlock with', 'open with']
        if any(word in action_lower for word in usage_words):
            for item_type, patterns in item_patterns.items():
                for pattern in patterns:
                    if pattern in action_lower:
                        # Only consume true consumables; durable gear (weapons/armor/rope/keys) should remain
                        consumable_types = {'potion', 'scroll', 'book', 'treasure'}
                        if item_type not in consumable_types:
                            continue
                        # Check if player has this item
                        inventory = memory.get_fact("inventory") or []
                        for item in inventory:
                            if pattern in item.lower():
                                memory.remove_item(item, turn)
                                memory.add_event("item_used", f"Used {item}", turn)
                                break
        
        # Check for locked doors/chests that need keys
        if 'locked' in outcome_lower and 'door' in outcome_lower:
            memory.add_event("locked_door", "Encountered locked door", turn)
        
        # Check for important locations
        if any(word in outcome_lower for word in ['chamber', 'room', 'hall', 'temple', 'shrine']):
            location = outcome_lower[:50]
            memory.add_event("location", location, turn)

    def _log_decision(self, state: GameState, outcome: str, encounter_type: str, dice_roll: int):
        """Log GM's reasoning and outcome"""
        self.logger.log_event(state['session_id'], {
            "turn": state['turn_count'],
            "agent": "GM",
            "player_action": state['current_action'],
            "gm_outcome": outcome,
            "encounter_type": encounter_type,
            "dice_roll": dice_roll,
            "scene": state['scene_description']
        })
    
class PlayerAgent:
    """Player agent - decides what action to take"""

    def __init__(self, model_name: str = "llama-3.1-8b-instant", temperature: float = 0.6):
        self.llm = ChatGroq(model=model_name, temperature=temperature)
        self.logger = SessionLogger()

    def __call__(self, state: GameState) -> dict:
        """Decide on next action based on current context"""
        from .hp_tracker import read_hp_from_memory, validate_hp, sync_hp_to_memory, sync_hp_to_state
        
        # PRINCIPLE: Read early (before operations)
        # Get HP from memory FIRST (source of truth) before doing anything
        memory = MemoryManager.from_dict(state.get('memory', {}))
        
        # CRITICAL: Sync HP from memory to state FIRST (in case state is stale)
        sync_hp_to_state(state, memory)
        
        # Now read HP from memory (source of truth)
        current_hp = read_hp_from_memory(memory)
        char = state.get('player_character', {}).copy()
        max_hp = char.get('max_hp', 20)
        
        # If memory doesn't have HP, use state as fallback and store in memory
        if current_hp is None:
            current_hp = char.get('hp', max_hp)
            current_hp = validate_hp(current_hp, max_hp)
            sync_hp_to_memory(memory, current_hp, max_hp, state.get('turn_count', 0))
            # Update state memory dict
            state["memory"] = memory.to_dict()
        
        # Validate HP
        current_hp = validate_hp(current_hp, max_hp)
        # Always write back HP to memory to keep continuity
        sync_hp_to_memory(memory, current_hp, max_hp, state.get('turn_count', 0))
        
        # Update state with correct HP before building prompt (so prompt shows correct HP)
        state_with_correct_hp = {**state, "player_character": {**char, "hp": current_hp, "max_hp": max_hp}}

        # Build player prompt (will use HP from memory via updated state)
        player_prompt = self._build_prompt(state_with_correct_hp)

        # Get player's action
        messages = [SystemMessage(content=player_prompt)]
        response = self.llm.invoke(messages)
        action = response.content

        # Log the decision (will use HP from memory)
        self._log_action(state_with_correct_hp, action)

        return {
            "current_action": action,
            "turn_count": state['turn_count'] + 1,
            "messages": [HumanMessage(
                content=f"Player: {action}",
                name=char['name']
            )],
            # CRITICAL: Preserve HP (PlayerAgent never changes HP)
            "player_character": {
                **char,
                "hp": current_hp,
                "max_hp": max_hp
            },
            "memory": memory.to_dict()
        }
    
    def _build_prompt(self, state: GameState) -> str:
        """Construct the player's decision-making prompt"""
        from .hp_tracker import read_hp_from_memory, validate_hp
        
        char = state['player_character']
        max_hp = char.get('max_hp', 20)
        
        # PRINCIPLE: Read early (before building prompt)
        # Get HP from memory (source of truth) for prompt
        memory = MemoryManager.from_dict(state.get('memory', {}))
        memory_hp = read_hp_from_memory(memory)
        display_hp = validate_hp(memory_hp if memory_hp is not None else char.get('hp', max_hp), max_hp)

        context = state['action_result'] if state['action_result'] else 'The adventure begins...'

        # Check for clues to follow up on
        clues = state.get('environmental_clues', [])
        clues_note = ""
        if clues:
            clues_note = f"\n🔍 You noticed earlier: {', '.join(clues[:2])}. Consider investigating these if relevant."
        
        # Encourage variety
        recent = state.get('recent_encounters', [])
        variety_note = ""
        if len(recent) >= 2 and recent[-1] == recent[-2]:
            variety_note = f"\n💡 Try something different - you've been doing {recent[-1]} encounters. Consider combat, exploration, or social interaction."

        return f"""You are {char['name']}, a {char['class']} in a D&D adventure.

Current Scene: {state['scene_description']}

What just happened: {context}

Your status:
- HP: {display_hp}/{char['max_hp']}
- Inventory: {', '.join(char['inventory'])}
{clues_note}
{variety_note}

Decide what action you want to take next. Be creative and engage with the world. 
Vary your actions: explore, fight, investigate, interact, or use items.
State your action in first person (e.g., "I search the room" or "I attack the goblin").

Respond with ONLY your action, nothing else."""

    def _log_action(self, state: GameState, action: str):
        """Log player's decision"""
        from .hp_tracker import read_hp_from_memory, validate_hp, sync_hp_to_state
        
        # PRINCIPLE: Read early (before logging)
        # Get HP from memory (source of truth) before logging
        memory = MemoryManager.from_dict(state.get('memory', {}))
        
        # CRITICAL: Sync HP from memory to state FIRST (in case state is stale)
        sync_hp_to_state(state, memory)
        
        # Now read HP from memory (source of truth)
        memory_hp = read_hp_from_memory(memory)
        
        # Get character state
        char = state['player_character'].copy()
        max_hp = char.get('max_hp', 20)
        
        # Update HP from memory if available (more reliable than state)
        if memory_hp is not None:
            char['hp'] = validate_hp(memory_hp, max_hp)
        else:
            # Fallback to state HP
            char['hp'] = validate_hp(char.get('hp', max_hp), max_hp)
        
        self.logger.log_event(state['session_id'], {
            "turn": state['turn_count'],
            "agent": "Player",
            "action": action,
            "character_state": char  # Use updated character with correct HP
        })