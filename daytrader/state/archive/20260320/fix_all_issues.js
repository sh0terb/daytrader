const fs = require('fs');
const path = require('path');

// Read all state files
const currentStatePath = path.join(__dirname, 'current_state.json');
const locationsPath = path.join(__dirname, 'locations.json');
const charactersPath = path.join(__dirname, 'characters.json');

let currentState = JSON.parse(fs.readFileSync(currentStatePath, 'utf8'));
let locations = JSON.parse(fs.readFileSync(locationsPath, 'utf8'));
let characters = JSON.parse(fs.readFileSync(charactersPath, 'utf8'));

console.log('=== BEFORE FIX ===');
console.log('Current state:', JSON.stringify(currentState, null, 2));
console.log('\nLocations:', JSON.stringify(locations, null, 2));
console.log('\nCharacters:', JSON.stringify(characters, null, 2));

// Fix 1: Ensure locations object has proper structure
if (!locations.locations || !Array.isArray(locations.locations)) {
  locations = {
    locations: [
      { id: 'tavern', name: 'The Rusty Tankard Tavern', description: 'A cozy tavern with a warm fireplace.' },
      { id: 'market', name: 'Market Square', description: 'A bustling marketplace.' },
      { id: 'forest', name: 'Enchanted Forest', description: 'A mystical forest on the outskirts.' },
      { id: 'dungeon', name: 'Dark Dungeon', description: 'A dangerous dungeon beneath the castle.' },
      { id: 'castle', name: 'Castle Entrance', description: 'The grand entrance to the castle.' }
    ]
  };
}

// Fix 2: Ensure all characters have valid locations
const validLocationIds = locations.locations.map(l => l.id);
console.log('\nValid location IDs:', validLocationIds);

if (characters.characters) {
  characters.characters.forEach(char => {
    if (!char.location || !validLocationIds.includes(char.location)) {
      console.log(`Fixing location for character ${char.name}: ${char.location} -> tavern`);
      char.location = 'tavern';
    }
  });
}

// Fix 3: Ensure current state references valid locations
if (currentState.current_location && !validLocationIds.includes(currentState.current_location)) {
  console.log(`Fixing current_location: ${currentState.current_location} -> tavern`);
  currentState.current_location = 'tavern';
}

// Fix 4: Ensure all parties have characters in the same location
if (currentState.parties) {
  currentState.parties.forEach(party => {
    if (party.members && party.members.length > 0) {
      // Get first member's location
      const firstMember = characters.characters.find(c => c.id === party.members[0]);
      if (firstMember) {
        const partyLocation = firstMember.location;
        // Ensure all members are in the same location
        party.members.forEach(memberId => {
          const member = characters.characters.find(c => c.id === memberId);
          if (member && member.location !== partyLocation) {
            console.log(`Moving party member ${member.name} to ${partyLocation}`);
            member.location = partyLocation;
          }
        });
        // Set party location
        party.location = partyLocation;
      }
    }
  });
}

// Write fixed files
fs.writeFileSync(locationsPath, JSON.stringify(locations, null, 2));
fs.writeFileSync(charactersPath, JSON.stringify(characters, null, 2));
fs.writeFileSync(currentStatePath, JSON.stringify(currentState, null, 2));

console.log('\n=== AFTER FIX ===');
console.log('Current state:', JSON.stringify(currentState, null, 2));
console.log('\nLocations:', JSON.stringify(locations, null, 2));
console.log('\nCharacters:', JSON.stringify(characters, null, 2));
console.log('\n=== FIXES APPLIED SUCCESSFULLY ===');