export const PLAYING_ROLES = [
  { value: "batter", label: "Specialist Batter" },
  { value: "pace_bowler", label: "Pace Bowler" },
  { value: "spin_bowler", label: "Spin Bowler" },
  { value: "wicketkeeper", label: "Wicketkeeper-Batter" },
  { value: "all_rounder", label: "All-Rounder" },
];

export const BATTING_STYLES = [
  { value: "right_hand", label: "Right-Handed" },
  { value: "left_hand", label: "Left-Handed" },
];

export const EXPERIENCE_LEVELS = [
  { value: "beginner", label: "Beginner" },
  { value: "club", label: "Club Cricketer" },
  { value: "academy", label: "Academy / Rep" },
  { value: "semi_pro", label: "Semi-Pro" },
  { value: "professional", label: "Professional" },
];

export const AGE_GROUPS = [
  { value: "junior_u15", label: "Junior (U15)" },
  { value: "youth_u19", label: "Youth (U19)" },
  { value: "adult", label: "Adult" },
  { value: "masters", label: "Masters" },
];

export const TOPIC_CATEGORIES = [
  { value: "general", label: "All Coaching" },
  { value: "batting", label: "Batting Coaching" },
  { value: "pace_bowling", label: "Pace Bowling" },
  { value: "spin_bowling", label: "Spin Bowling" },
  { value: "fielding", label: "Fielding & Keeping" },
  { value: "tactics", label: "Match Tactics" },
  { value: "fitness", label: "Fitness & Prehab" },
];

export const QUICK_COACHING_PROMPTS = [
  {
    label: "Fix falling over to off-side",
    topic: "batting",
    prompt:
      "I keep falling over to the off-side and getting LBW or bowled on my pads against pace. What technical cues and drills should I use?",
  },
  {
    label: "Build outswinger control",
    topic: "pace_bowling",
    prompt:
      "How do I grip and release an outswinger consistently without losing pace or accuracy on a good length?",
  },
  {
    label: "Generate spin dip & drift",
    topic: "spin_bowling",
    prompt:
      "What drills help a spinner impart more revolutions so the ball dips late and drifts before pitching?",
  },
  {
    label: "Powerplay batting approach",
    topic: "tactics",
    prompt:
      "Give me a clear powerplay batting strategy to score briskly while protecting early wickets.",
  },
];
