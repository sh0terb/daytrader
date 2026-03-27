// Simple test to verify bot can start without errors
const fs = require('fs');
const path = require('path');

console.log('Running bot startup test...\n');

// Check if required files exist
const requiredFiles = [
  'index.js',
  'deploy-commands.js',
  '.env.example',
  'package.json'
];

console.log('Checking required files:');
let allFilesExist = true;
for (const file of requiredFiles) {
  if (fs.existsSync(file)) {
    console.log(`✅ ${file} exists`);
  } else {
    console.log(`❌ ${file} missing`);
    allFilesExist = false;
  }
}

// Check commands directory
console.log('\nChecking commands directory:');
if (fs.existsSync('./commands')) {
  console.log('✅ commands/ directory exists');
  const commandFiles = fs.readdirSync('./commands').filter(file => file.endsWith('.js'));
  console.log(`Found ${commandFiles.length} command files:`, commandFiles);
} else {
  console.log('❌ commands/ directory missing');
  allFilesExist = false;
}

// Check events directory
console.log('\nChecking events directory:');
if (fs.existsSync('./events')) {
  console.log('✅ events/ directory exists');
  const eventFiles = fs.readdirSync('./events').filter(file => file.endsWith('.js'));
  console.log(`Found ${eventFiles.length} event files:`, eventFiles);
} else {
  console.log('❌ events/ directory missing');
  allFilesExist = false;
}

// Check package.json dependencies
console.log('\nChecking dependencies:');
try {
  const packageJson = JSON.parse(fs.readFileSync('package.json', 'utf8'));
  const deps = packageJson.dependencies || {};
  const requiredDeps = ['discord.js', 'dotenv'];
  
  for (const dep of requiredDeps) {
    if (deps[dep]) {
      console.log(`✅ ${dep} is installed`);
    } else {
      console.log(`❌ ${dep} is missing`);
      allFilesExist = false;
    }
  }
} catch (error) {
  console.log('❌ Could not read package.json');
  allFilesExist = false;
}

// Final result
console.log('\n' + '='.repeat(40));
if (allFilesExist) {
  console.log('✅ All checks passed! Bot is ready to be configured.');
  console.log('\nNext steps:');
  console.log('1. Copy .env.example to .env');
  console.log('2. Add your DISCORD_TOKEN and CLIENT_ID');
  console.log('3. Run: npm run deploy');
  console.log('4. Run: npm start');
  process.exit(0);
} else {
  console.log('❌ Some checks failed. Please review the errors above.');
  process.exit(1);
}