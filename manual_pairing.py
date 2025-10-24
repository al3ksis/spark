
#!/usr/bin/env python3
"""
Manual pairing script with Slack output.

- Pairs people by matching interests to others' skills.
- Adds diversity (no default seed, top-k sampling, optional history to avoid repeats).
- Writes pairs.csv, unmatched.csv, and optional Slack-ready text.

Usage:
  python3 manual_pairing.py --input people.csv --output pairs.csv --unmatched_out unmatched.csv --slack_out slack.txt
"""
import argparse
import csv
import random
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional, Any

# Constants
DEFAULT_TOP_K = 5
CSV_HEADERS = ["date", "person_a", "person_b", "basis", "matched_skill", "reason", "q1", "q2", "q3"]
UNMATCHED_HEADERS = ["person_id", "name"]
REQUIRED_INPUT_COLUMNS = ["person_id", "name", "skills", "interests"]

# Question banks
SKILL_QUESTIONS = [
    "What do you wish you had known when you first started with {skill}?",
    "Can you walk me through your typical workflow when working with {skill}?",
    "What's a common mistake people make with {skill}?",
    "How did you learn {skill}? What was your learning path?",
    "What's the most interesting project you've worked on using {skill}?",
    "What's the best piece of advice you've received about {skill}?",
    "What separates someone who's good at {skill} from someone who's great at it?",
    "What's the most challenging aspect of {skill} that you've mastered?",
    "How has your approach to {skill} evolved over time?",
    "What are the limitations of {skill} that people should be aware of?",
    "What's something about {skill} that surprises most people?",
    "What would you do differently if you were starting with {skill} today?",
    "What's a mistake you made with {skill} that taught you an important lesson?",
    "Have you used {skill} in the past few weeks? What were you working on?",
    "What's the last thing you built or worked on using {skill}?",
    "Did you run into any challenges with {skill} recently? How did you solve them?",
    "What's something new you learned about {skill} in the past month?",
    "Are you currently working on anything with {skill} that you're excited about?",
    "What's a recent 'win' you had using {skill}?",
    "Is there something with {skill} you've been meaning to try but haven't gotten around to yet?",
    "Have you noticed any changes or updates to {skill} lately that caught your attention?"
]

UNIVERSAL_QUESTIONS = [
    "What's the most frustrating technical challenge you've faced in the last few months?",
    "Is there a recurring problem in your work that you wish someone could help you solve?",
    "What part of your job feels harder than it should be?",
    "What's something you keep getting stuck on that you'd love a fresh perspective on?",
    "What's a painful lesson you learned from a project that went wrong?",
    "What's something you recently figured out that made your work easier?",
    "Have you had any 'aha moments' lately that changed how you approach your work?",
    "What's a small change you made that had a surprisingly big impact?",
    "What's the best advice you've received recently about your work?",
    "What's something you used to think was true but changed your mind about?",
    "What tool or technique have you started using that you wish you'd discovered earlier?",
    "Is there a process or ritual that helps you do your best work?",
    "What's a tool everyone uses that you think is overrated, and why?",
    "How do you organize your work to stay productive and focused?",
    "What skill or area do you want to develop next in your career?",
    "What's something you're working on that you're really excited about?",
    "If you could shadow anyone for a day to learn from them, who would it be and why?",
    "What's a professional goal you have for this quarter?",
    "What makes a good code review / design critique / team meeting in your opinion?",
    "How do you like to receive feedback on your work?",
    "What's the best collaboration you've had with someone from a different discipline?",
    "What do you wish other people understood better about your role or work?",
    "What project are you most proud of and why?",
    "Tell me about a time when you had to learn something completely new under pressure.",
    "What's the most creative solution you've come up with to solve a problem?",
    "What's a trend in our industry that you're skeptical about?",
    "What's something new in tech/design/our field that you're curious to try?",
    "What do you think will be important for us to learn in the next year or two?",
    "What part of your work energizes you the most?",
    "How do you recharge after a challenging day or week?",
    "What's something you do outside of work that influences how you work?"
]

def parse_skills(skills_str: Optional[str]) -> Dict[str, int]:
    """Parse skills string into a dictionary with skill levels."""
    skills = {}
    for part in (skills_str or "").split(";"):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            skill, level = part.split(":", 1)
            try:
                skills[skill.strip()] = int(level.strip())
            except ValueError:
                skills[skill.strip()] = 1
        else:
            skills[part.strip()] = 1
    return skills

def parse_interests(interests_str: Optional[str]) -> List[str]:
    """Parse interests string into a list of interests."""
    return [s.strip() for s in (interests_str or "").split(";") if s.strip()]

def validate_csv_headers(headers: List[str], required: List[str], filename: str) -> None:
    """Validate that CSV has required headers."""
    missing = [col for col in required if col not in headers]
    if missing:
        raise ValueError(f"Missing required columns in {filename}: {missing}")

def load_people(path: str) -> List[Dict[str, Any]]:
    """Load people data from CSV file with error handling and validation."""
    if not Path(path).exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise ValueError(f"Empty or invalid CSV file: {path}")
            
            validate_csv_headers(list(reader.fieldnames), REQUIRED_INPUT_COLUMNS, path)
            
            person_ids = set()
            for row_num, r in enumerate(reader, start=2):  # Start at 2 since header is row 1
                person_id = r.get("person_id", "").strip()
                if not person_id:
                    raise ValueError(f"Empty person_id in row {row_num} of {path}")
                
                if person_id in person_ids:
                    raise ValueError(f"Duplicate person_id '{person_id}' in row {row_num} of {path}")
                person_ids.add(person_id)
                
                name = r.get("name", "").strip()
                if not name:
                    raise ValueError(f"Empty name for person_id '{person_id}' in row {row_num} of {path}")
                
                rows.append({
                    "person_id": person_id,
                    "name": name,
                    "skills": parse_skills(r.get("skills", "")),
                    "interests": parse_interests(r.get("interests", "")),
                })
    except csv.Error as e:
        raise ValueError(f"CSV parsing error in {path}: {e}")
    except UnicodeDecodeError as e:
        raise ValueError(f"Encoding error in {path}: {e}")
    
    if not rows:
        raise ValueError(f"No valid data found in {path}")
    
    return rows

def load_recent_pairs(history_path: Optional[str], avoid_recent_rounds: int) -> Set[frozenset]:
    """Load recent pairs from history CSV to avoid repeating them."""
    if not history_path:
        return set()
        
    try:
        with open(history_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except FileNotFoundError:
        return set()
    except (csv.Error, UnicodeDecodeError) as e:
        print(f"Warning: Error reading history file {history_path}: {e}", file=sys.stderr)
        return set()

    by_date = defaultdict(list)
    for r in rows:
        d = r.get("date", "").strip()
        a = r.get("person_a", "").strip()
        b = r.get("person_b", "").strip()
        if d and a and b:
            by_date[d].append((a, b))
    
    dates_sorted = sorted(by_date.keys(), reverse=True)
    recent_dates = set(dates_sorted[:avoid_recent_rounds]) if avoid_recent_rounds > 0 else set(dates_sorted)
    recent_pairs = set()
    for d in recent_dates:
        for a, b in by_date[d]:
            recent_pairs.add(frozenset([a, b]))
    return recent_pairs

def skill_match_pairs(people: List[Dict[str, Any]], min_level: int, relax_level: int, 
                     top_k: int, recent_pairs: Set[frozenset]) -> Tuple[List[Tuple[str, str, str, Optional[str]]], Set[str]]:
    """Match people based on skill-interest pairs with fallback levels."""
    available = set(p["person_id"] for p in people)
    by_id = {p["person_id"]: p for p in people}
    name_by_id = {p["person_id"]: p["name"] for p in people}
    pairs = []

    # Build expert index once
    experts = defaultdict(list)
    for p in people:
        for sk, lvl in p["skills"].items():
            experts[sk].append((p["person_id"], lvl))

    seeker_order = sorted(available)
    random.shuffle(seeker_order)

    def pick_candidate(cands: List[Tuple[str, int]]) -> str:
        """Pick a candidate from top-k highest skilled options."""
        cands.sort(key=lambda t: t[1], reverse=True)
        pool = cands[:max(1, top_k)]
        return random.choice(pool)[0]

    for aid in seeker_order:
        if aid not in available:
            continue
        Aname = name_by_id[aid]
        A = by_id[aid]
        chosen = None
        matched_skill = None

        # Try strict level first
        for skill in A["interests"]:
            cands = [(pid, lvl) for (pid, lvl) in experts.get(skill, [])
                     if pid in available and pid != aid and lvl >= min_level
                     and frozenset([Aname, name_by_id[pid]]) not in recent_pairs]
            if cands:
                chosen = pick_candidate(cands)
                matched_skill = skill
                break
                
        # Try relaxed level if no strict match
        if not chosen:
            for skill in A["interests"]:
                cands = [(pid, lvl) for (pid, lvl) in experts.get(skill, [])
                         if pid in available and pid != aid and lvl >= relax_level
                         and frozenset([Aname, name_by_id[pid]]) not in recent_pairs]
                if cands:
                    chosen = pick_candidate(cands)
                    matched_skill = skill
                    break

        if chosen:
            pairs.append((aid, chosen, "skill", matched_skill))
            available.discard(aid)
            available.discard(chosen)
    return pairs, available

def random_pairs(unmatched_ids: Set[str], name_by_id: Dict[str, str], 
                recent_pairs: Set[frozenset]) -> Tuple[List[Tuple[str, str, str, None]], List[str]]:
    """Pair remaining unmatched people randomly, avoiding recent pairs."""
    ids = list(unmatched_ids)
    random.shuffle(ids)
    pairs = []
    used = set()
    
    for i in range(len(ids)):
        if ids[i] in used:
            continue
        for j in range(i + 1, len(ids)):
            if ids[j] in used:
                continue
            if frozenset([name_by_id[ids[i]], name_by_id[ids[j]]]) in recent_pairs:
                continue
            pairs.append((ids[i], ids[j], "random", None))
            used.add(ids[i])
            used.add(ids[j])
            break
    
    leftover = [uid for uid in ids if uid not in used]
    return pairs, leftover

def make_questions(basis: str, skill: Optional[str]) -> List[str]:
    """Generate conversation questions based on pairing basis and skill."""
    if basis == "skill" and skill:
        skill_qs = random.sample(SKILL_QUESTIONS, k=2)
        universal_qs = random.sample(UNIVERSAL_QUESTIONS, k=1)
        return [q.format(skill=skill) for q in skill_qs] + universal_qs
    else:
        return random.sample(UNIVERSAL_QUESTIONS, k=3)

def build_slack_text(pairs: List[Tuple[str, str, str, Optional[str]]], 
                    by_id: Dict[str, Dict[str, Any]], today: str) -> str:
    """Build Slack-formatted text for the pairings."""
    lines = []
    lines.append(f"*Pairings for {today}*")
    lines.append("")
    
    for aid, bid, basis, skill in pairs:
        A = by_id[aid]
        B = by_id[bid]
        if basis == "skill" and skill:
            header = f":busts_in_silhouette: *{A['name']}* × *{B['name']}*  — _Interest-skill match on *{skill}*_"
        else:
            header = f":busts_in_silhouette: *{A['name']}* × *{B['name']}*  — _Random pairing_"
        
        q1, q2, q3 = make_questions(basis, skill)
        lines.append(header)
        lines.append(f"> 1) {q1}")
        lines.append(f"> 2) {q2}")
        lines.append(f"> 3) {q3}")
        lines.append("")
    
    return "\n".join(lines)

def validate_args(args: argparse.Namespace) -> None:
    """Validate command line arguments."""
    if args.min_level < 1 or args.min_level > 10:
        raise ValueError("min_level must be between 1 and 10")
    if args.relax_level < 1 or args.relax_level > 10:
        raise ValueError("relax_level must be between 1 and 10")
    if args.avoid_recent_rounds < 0:
        raise ValueError("avoid_recent_rounds must be non-negative")
    if args.min_level < args.relax_level:
        raise ValueError("min_level should be >= relax_level")

def write_pair_row(writer: csv.writer, today: str, by_id: Dict[str, Dict[str, Any]], 
                  aid: str, bid: str, basis: str, skill: Optional[str]) -> None:
    """Write a single pair row to CSV with generated questions."""
    A = by_id[aid]
    B = by_id[bid]
    reason = f"Interest-skill match on {skill}" if basis == "skill" else "No expert match found; paired randomly"
    q1, q2, q3 = make_questions(basis, skill)
    writer.writerow([today, A["name"], B["name"], basis, skill or "", reason, q1, q2, q3])

def write_pairs_csv(filepath: str, pairs: List[Tuple[str, str, str, Optional[str]]], 
                   by_id: Dict[str, Dict[str, Any]], today: str) -> None:
    """Write pairs to CSV file."""
    try:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADERS)
            for aid, bid, basis, skill in pairs:
                write_pair_row(writer, today, by_id, aid, bid, basis, skill)
    except IOError as e:
        raise IOError(f"Failed to write pairs CSV {filepath}: {e}")

def write_unmatched_csv(filepath: str, leftover: List[str], by_id: Dict[str, Dict[str, Any]]) -> None:
    """Write unmatched people to CSV file."""
    try:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(UNMATCHED_HEADERS)
            for uid in leftover:
                p = by_id[uid]
                writer.writerow([p["person_id"], p["name"]])
    except IOError as e:
        raise IOError(f"Failed to write unmatched CSV {filepath}: {e}")

def append_to_history(filepath: str, pairs: List[Tuple[str, str, str, Optional[str]]], 
                     by_id: Dict[str, Dict[str, Any]], today: str) -> None:
    """Append new pairs to history CSV file."""
    try:
        need_header = not Path(filepath).exists()
        with open(filepath, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if need_header:
                writer.writerow(CSV_HEADERS)
            for aid, bid, basis, skill in pairs:
                write_pair_row(writer, today, by_id, aid, bid, basis, skill)
    except IOError as e:
        raise IOError(f"Failed to write history CSV {filepath}: {e}")

def write_slack_output(filepath: str, pairs: List[Tuple[str, str, str, Optional[str]]], 
                      by_id: Dict[str, Dict[str, Any]], today: str) -> None:
    """Write Slack-formatted output to file."""
    try:
        slack_text = build_slack_text(pairs, by_id, today)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(slack_text)
    except IOError as e:
        raise IOError(f"Failed to write Slack output {filepath}: {e}")

def main() -> None:
    """Main function to orchestrate the pairing process."""
    ap = argparse.ArgumentParser(description="Manual pairing script with Slack output")
    ap.add_argument("--input", default="people_skills_template.csv", 
                   help="CSV with person_id,name,skills,interests")
    ap.add_argument("--output", default="pairs.csv", 
                   help="Output CSV for pairs and questions")
    ap.add_argument("--unmatched_out", default="unmatched.csv", 
                   help="Output CSV for anyone left unmatched")
    ap.add_argument("--min_level", type=int, default=4, 
                   help="Strict threshold for expert match (1-10)")
    ap.add_argument("--relax_level", type=int, default=3, 
                   help="Relaxed threshold if no strict match (1-10)")
    ap.add_argument("--seed", type=int, default=None, 
                   help="Random seed. Default None = different each run")
    ap.add_argument("--history_in", type=str, default=None, 
                   help="Existing pairs.csv to avoid repeating recent pairs")
    ap.add_argument("--history_out", type=str, default=None, 
                   help="Append new pairs to this CSV for future runs")
    ap.add_argument("--avoid_recent_rounds", type=int, default=3, 
                   help="Avoid repeating pairs seen in last N dates")
    ap.add_argument("--slack_out", type=str, default=None, 
                   help="Optional path to write Slack-ready text")
    
    args = ap.parse_args()

    try:
        validate_args(args)
        
        if args.seed is not None:
            random.seed(args.seed)

        # Load data
        people = load_people(args.input)
        by_id = {p["person_id"]: p for p in people}
        name_by_id = {p["person_id"]: p["name"] for p in people}

        # Load history if provided
        recent_pairs = load_recent_pairs(args.history_in, args.avoid_recent_rounds)

        # Perform pairing
        pairs_skill, unmatched = skill_match_pairs(people, args.min_level, args.relax_level, 
                                                  DEFAULT_TOP_K, recent_pairs)
        pairs_rand, leftover = random_pairs(unmatched, name_by_id, recent_pairs)
        all_pairs = pairs_skill + pairs_rand

        today = date.today().isoformat()

        # Write outputs
        write_pairs_csv(args.output, all_pairs, by_id, today)
        write_unmatched_csv(args.unmatched_out, leftover, by_id)
        
        if args.history_out:
            append_to_history(args.history_out, all_pairs, by_id, today)
        
        if args.slack_out:
            write_slack_output(args.slack_out, all_pairs, by_id, today)

        # Summary
        output_files = [args.output, args.unmatched_out]
        if args.slack_out:
            output_files.append(args.slack_out)
        
        files_str = ", ".join(output_files)
        print(f"Wrote {files_str}. {len(all_pairs)} pairs; leftover: {len(leftover)}.")
        
    except (ValueError, FileNotFoundError, IOError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
