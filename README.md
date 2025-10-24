# Spark

A Python script for intelligent people pairing based on skills and learning interests, with support for conversation starters and Slack integration.

## Overview

The `manual_pairing.py` script creates optimal learning partnerships by matching people who want to learn specific skills with those who have expertise in those areas. It includes sophisticated features like avoiding recent pairings, generating conversation starters, and outputting Slack-ready messages.

## How It Works

### Pairing Algorithm

1. **Skill-Interest Matching**: The script first tries to pair people based on their learning interests and others' skills
   - Matches learners who want to learn skill X with experts who have skill X at level 4+ (configurable)
   - If no high-level expert is found, relaxes to level 3+ (configurable)
   - Uses top-K sampling for diversity (randomly picks from top 5 candidates by default)

2. **Random Pairing**: People who couldn't be matched by skills are paired randomly

3. **History Avoidance**: Optionally avoids pairing people who were recently paired together

### Input Format

The script expects a CSV file with columns:
- `person_id`: Unique identifier for each person
- `name`: Person's name
- `skills`: Semicolon-separated skills with levels (e.g., "Python:5;JavaScript:3;React:4")
- `interests`: Semicolon-separated learning interests (e.g., "Machine Learning;DevOps;Testing")

### Example Input CSV
```csv
person_id,name,skills,interests
u001,Alex Rautio,Android native:5;Infrastructure:3;Swift:4;Network engineering:2;Django:3,Linode / Upcloud;Application architecture;Clojure
u002,Bea Korhonen,C#:3;Security:3;Performance & load testing:5;Application architecture:2;ClojureScript:2;Ansible:5,Accessibility development;AWS;PostgreSQL
u003,Chris Niemi,Clojure:5;Performance & load testing:3;PostgreSQL:4;C#:4;AWS:5,HTMX;PL/pgSQL
```

## Usage

### Basic Usage
```bash
python3 manual_pairing.py --input people_skills.csv --output pairs.csv --slack_out slack_message.txt
```

### Advanced Usage with All Options
```bash
python3 manual_pairing.py \
  --input people_skills.csv \
  --output pairs.csv \
  --unmatched_out unmatched.csv \
  --min_level 4 \
  --relax_level 3 \
  --history_in previous_pairs.csv \
  --history_out all_pairs_history.csv \
  --avoid_recent_rounds 3 \
  --slack_out slack_message.txt \
  --seed 42
```

## Command Line Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `--input` | `people_skills.csv` | Input CSV with person data |
| `--output` | `pairs.csv` | Output CSV with pairs and conversation questions |
| `--unmatched_out` | `unmatched.csv` | Output CSV for unmatched people |
| `--min_level` | `4` | Minimum skill level for expert matching |
| `--relax_level` | `3` | Relaxed skill level if no experts found |
| `--history_in` | `None` | Previous pairs CSV to avoid recent matches |
| `--history_out` | `None` | Append new pairs to this file for future reference |
| `--avoid_recent_rounds` | `3` | Avoid pairs from last N pairing rounds |
| `--slack_out` | `None` | Output file for Slack-formatted message |
| `--seed` | `None` | Random seed for reproducible results |

## Output Files

### 1. Pairs CSV (`pairs.csv`)
Contains the generated pairs with conversation starters:
```csv
date,person_a,person_b,basis,matched_skill,reason,q1,q2,q3
2024-10-10,Alice Smith,Bob Johnson,skill,Python,Interest-skill match on Python,"What do you wish you had known...","Can you walk me through...","What's a common mistake..."
```

### 2. Unmatched CSV (`unmatched.csv`)
Lists people who couldn't be paired:
```csv
person_id,name
3,Carol Davis
```

### 3. Slack Output (`slack_message.txt`)
Ready-to-post Slack message with emoji formatting:
```
*Pairings for 2024-10-10*

:busts_in_silhouette: *Alice Smith* × *Bob Johnson*  — _Interest-skill match on *Python*_
> 1) What do you wish you had known when you first started with Python?
> 2) Can you walk me through your typical workflow when working with Python?
> 3) What's the most frustrating technical challenge you've faced in the last few months?
```

## Features

### Conversation Starters
The script automatically generates 3 conversation questions for each pair:
- **Skill-based questions** (2): Focused on the matched skill when pairs are based on expertise
- **Universal questions** (1): General professional development topics

### Diversity & Randomization
- **No fixed seed**: Each run produces different results by default
- **Top-K sampling**: Randomly selects from top candidates instead of always picking the highest-skilled person
- **Shuffled processing**: People are processed in random order

### History Management
- **Avoid recent pairs**: Prevent the same people from being paired in consecutive rounds
- **Configurable lookback**: Set how many recent rounds to avoid (default: 3)
- **Persistent history**: Automatically append new pairs to history file for future runs

## Example Workflow

1. **Prepare input**: Create a CSV with your team's skills and learning interests
2. **Run pairing**: Execute the script with desired parameters
3. **Review output**: Check the pairs.csv for generated matches
4. **Share results**: Use the Slack output to post pairings to your team channel
5. **Track history**: Use the history output for future pairing rounds

## Algorithm Details

### Skill Level Interpretation
- **5**: Expert level - can teach and mentor others
- **4**: Advanced - strong practical experience
- **3**: Intermediate - comfortable with basics
- **2**: Beginner - learning fundamentals
- **1**: Novice - just getting started

### Pairing Priority
1. **Interest → High-level skill** (level 4+)
2. **Interest → Medium-level skill** (level 3+)
3. **Random pairing** (when no skill matches available)

### Randomization Strategy
- Shuffles the order people are processed
- When multiple experts are available, randomly picks from top-K candidates
- Ensures different results each run while maintaining quality matches

## Tips for Best Results

1. **Accurate skill levels**: Encourage honest self-assessment of skill levels
2. **Specific interests**: Use specific skill names that match the skills others list
3. **Regular updates**: Update the input CSV as people's skills and interests evolve
4. **History tracking**: Use the history feature to ensure fair rotation of partnerships
5. **Feedback loop**: Ask participants for feedback to improve the question bank

## Integration with Team Workflows

- **Weekly/Bi-weekly pairing**: Run regularly for ongoing learning culture
- **Slack integration**: Direct posting to team channels
- **Calendar integration**: Use output to create calendar invites
- **Learning tracking**: Combine with learning logs to track skill development