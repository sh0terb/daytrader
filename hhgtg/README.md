# The Hitchhiker's Guide to the Galaxy

Play the classic Infocom text adventure with save/restore functionality and hints!

## Quick Start

```bash
# Start a new game
./play.sh

# Load a saved game
./play.sh my-save.sav

# List all saves
./saves.sh list

# View hints
cat references/quick-hints.md
```

## In-Game Commands

### Essential Commands
- `save` - Save your progress
- `restore` - Load a saved game  
- `look` or `l` - Look around
- `inventory` or `i` - Check what you're carrying
- `score` - See your current score
- `quit` - Exit the game

### Movement
- `north`, `south`, `east`, `west` (or `n`, `s`, `e`, `w`)
- `up`, `down`, `in`, `out`

### Actions
- `take <item>` - Pick up something
- `drop <item>` - Drop something
- `examine <item>` or `x <item>` - Look closely at something
- `open <thing>`, `close <thing>`
- `put <item> in/on <container>`

## Save File Tips

Name your saves descriptively:
```
saves/start-game.sav
saves/got-babel-fish.sav
saves/before-vogon.sav
saves/on-spaceship.sav
```

## Getting Help

1. **In-game hints**: Read `references/quick-hints.md`
2. **Stuck on a puzzle**: Ask the agent for a hint
3. **Full walkthrough**: Available online at https://www.eristic.net/games/infocom/hhgg.html

## Files & Directories

```
hhgtg/
├── play.sh              # Main game launcher
├── saves.sh             # Save management
├── saves/               # Your save files go here
├── transcripts/         # Game transcripts (script command)
└── references/          # Hints and guides
    └── quick-hints.md   # Essential puzzle solutions
```

## Tips for Playing

1. **Save often!** The game is designed to be difficult
2. **Try everything** - unusual commands often work
3. **Read item descriptions** carefully - they contain clues
4. **Keep your towel** at all times
5. **The Babel Fish puzzle is notorious** - don't feel bad using hints

## Playing via Agent

You can ask the OpenClaw agent to play for you:

> "Play HHGTG and explore the bedroom"
> "In HHGTG, save the game as 'bedroom-explored'"
> "Give me a hint for the Babel Fish puzzle"
> "Continue my HHGTG game from the last save"

The agent can execute commands, provide hints, and manage saves for you!

## Skill Documentation

Full skill documentation: `~/.openclaw/skills/hhgtg/SKILL.md`

---

**DON'T PANIC!** 🐬