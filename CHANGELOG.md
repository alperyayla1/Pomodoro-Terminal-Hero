# Changelog - Study Grind RPG

## Version 2.0 - MAJOR UPDATE (Current)

### 🎉 New Features

#### Database System
- **SQLite Database** replaces JSON saves
- Cannot corrupt or lose data
- Immediate session saving to database
- Robust data integrity
- Automatic database management

#### Atomic Habits Quest System
- **20+ unique quests** based on "Atomic Habits" by James Clear
- **Daily rotation** - different quests each day
- **Only 3 quests per day** - not overwhelming!
- Quest difficulty: Easy (1-2 sessions), Medium (3), Hard (4-6)
- Identity-based habits quests
- Process-focused quests
- Momentum-building quests

#### Navigation Improvements
- **Exit sessions anytime** - press 'q' or 'm' during focus
- **Proper confirmation** before quitting
- Never feel trapped in a session
- Smooth back navigation everywhere

#### Console Improvements
- **Perfect console clearing** across all platforms
- No more old text showing through
- Clean screen transitions
- Proper terminal handling for Windows/Mac/Linux

### 🔧 Technical Improvements

- SQLite3 database for all persistence
- Better error handling and recovery
- Database connection management
- Improved keyboard input handling
- Cross-platform compatibility fixes
- Memory-efficient session storage

### 📊 Quest System Details

**Atomic Habits Philosophy Implemented:**
- Make it easy to start (1-session quests)
- Stack small wins (progressive difficulty)
- Never miss twice (consistency rewards)
- Identity-based habits ("I Am Focused", "I Am Disciplined")
- Process over results ("Trust the Process", "Fall in Love with Process")
- 1% better each day ("Elite Grinder")

**Daily Quest Generation:**
- Seeded random selection based on date
- Consistent quests throughout the day
- 1 easy + 1 medium + 1 hard quest
- Rewards scale with difficulty (50-250 XP)

### 🐛 Bugs Fixed

- Fixed console not clearing properly between screens
- Fixed inability to exit focus sessions
- Fixed save file corruption issues (using SQLite now)
- Fixed quest progress not saving correctly
- Fixed streak calculation edge cases
- Fixed database connection not closing properly

### 💾 Save System Changes

**Old (V1):**
- JSON file (`study_grind_save.json`)
- Could corrupt with crashes
- Manual serialization/deserialization

**New (V2):**
- SQLite database (`study_grind.db`)
- Cannot corrupt
- ACID compliant transactions
- Immediate writes
- Automatic backups possible

### 🎮 Gameplay Changes

- Focus sessions can be exited anytime (q/m keys)
- Quests refresh at midnight with new selection
- Only 3 manageable quests per day
- Better visual feedback during sessions
- Improved quest completion notifications

---

## Version 1.0 - Initial Release

### Features
- RPG progression system (levels, XP, stats)
- Pomodoro timer (25/5/15 min durations)
- 18+ achievements
- Basic quest system (3 fixed quests)
- Streak tracking
- Statistics dashboard
- Title system
- JSON-based saves
- Rich terminal UI

### Issues in V1
- JSON saves could corrupt
- Couldn't exit sessions early
- Console clearing issues
- Same quests every day
- Too many quests (overwhelming)

---

## Migration from V1 to V2

**Your progress is safe!**

When upgrading from V1 to V2:
1. V2 creates a new `study_grind.db` file
2. Your old `study_grind_save.json` is not deleted
3. You'll need to start fresh OR manually migrate data
4. Recommend starting fresh to experience new quest system

**To start fresh:**
1. Backup your old `study_grind_save.json` (optional)
2. Run the new version
3. Create your character
4. Enjoy the improved experience!

---

## Future Roadmap

### Planned Features
- [ ] More atomic habits quests (30+ total)
- [ ] Weekly challenges
- [ ] Custom quest creation
- [ ] Boss battle sessions (90 minutes)
- [ ] Themes/color schemes
- [ ] Export statistics to CSV
- [ ] Steam achievements integration
- [ ] Cloud backup support

### Under Consideration
- [ ] Mobile companion app
- [ ] Web dashboard
- [ ] Team/multiplayer features
- [ ] Custom music during sessions
- [ ] Integration with calendar apps
- [ ] Pomodoro technique variations
