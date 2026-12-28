import re
from datetime import date
from common.schemas import Task

tasks = [
    Task(id="P0001", name="Maya", profile="Student",
         desc="Review chapters four through six of biology notes before the unit exam",
         sleep=6.5, urg=8, est_mins=120, due_date=date(2027, 1, 8),
         life_event_context="Exam/Project Crunch", task_type="Study",
         difficulty=7),
    Task(id="P0002", name="Daniel", profile="Busy Worker",
         desc="Prepare the agenda and talking points for Monday's quarterly planning meeting",
         sleep=5.5, urg=9, est_mins=45, due_date=date(2026, 12, 28),
         task_type="Meeting", difficulty=4),
    Task(id="P0003", name="Aisha", profile="Perfectionist",
         desc="Compose and polish a personal statement for the graduate scholarship application",
         sleep=7.0, urg=6, est_mins=600, due_date=date(2027, 1, 15),
         assignment_scope="Project", task_type="Composing", difficulty=8.5),
    Task(id="P0004", name="Leo", profile="Chronic Procrastinator",
         desc="Finally read the assigned novel and jot down notes on each main character",
         sleep=4.5, urg=7, est_mins=300, due_date=date(2027, 1, 4),
         life_event_context="Holiday/Vacation", task_type="Reading"),
    Task(id="P0005", name="Priya", profile="Disciplined",
         desc="Update the monthly budget spreadsheet and send the summary to the finance team",
         sleep=8.0, urg=3, est_mins=60, due_date=date(2026, 12, 31),
         task_type="Work", difficulty=2),
]

# Aisha's week: Mon 28 Dec 2026 to Sun 3 Jan 2027
# (date, sleep hours, context)
_DAYS = {
    "mon": (date(2026, 12, 28), 7.0, "Normal Routine"),
    "tue": (date(2026, 12, 29), 6.5, "Normal Routine"),
    "wed": (date(2026, 12, 30), 6.0, "Normal Routine"),
    "thu": (date(2026, 12, 31), 5.5, "Holiday/Vacation"),
    "fri": (date(2027, 1, 1), 8.5, "Holiday/Vacation"),
    "sat": (date(2027, 1, 2), 8.0, "Normal Routine"),
    "sun": (date(2027, 1, 3), 7.5, "Normal Routine"),
}

# (day, type, scope, urg, difficulty, minutes, description)
_AISHA = [
    ("mon", "Work", "Task", 7, 3, 30, "Sort through the unread inbox and reply to every message that needs action"),
    ("mon", "Meeting", "Task", 6, 4, 60, "Attend the weekly team check-in and share progress on current open items"),
    ("mon", "Composing", "Project", 8, 7, 90, "Draft a rough outline for the scholarship personal statement with three themes"),
    ("mon", "Study", "Task", 5, 6, 60, "Review last semester's research methods notes and highlight any weak topic areas"),
    ("mon", "Reading", "Task", 4, 3, 45, "Read the scholarship guidelines carefully and list every required document and deadline"),
    ("tue", "Composing", "Project", 8, 8, 90, "Write the opening section of the personal statement about early academic motivation"),
    ("tue", "Work", "Task", 6, 5, 60, "Update the shared project tracker with current status and owners for each item"),
    ("tue", "Work", "Task", 7, 2, 20, "Email two former professors to request recommendation letters for the scholarship application"),
    ("tue", "Reading", "Task", 4, 5, 50, "Read two journal articles related to the proposed graduate research interest area"),
    ("tue", "Study", "Task", 5, 7, 75, "Work through practice problems on statistics to refresh hypothesis testing and regression"),
    ("wed", "Composing", "Project", 8, 8, 90, "Write the middle section of the statement describing research experience and impact"),
    ("wed", "Meeting", "Task", 6, 3, 30, "Meet with the academic advisor to discuss program choices and application strategy"),
    ("wed", "Work", "Task", 7, 6, 90, "Finish the monthly report and double check every figure against the source data"),
    ("wed", "Work", "Task", 5, 4, 45, "Revise the resume so it highlights leadership roles and recent research contributions clearly"),
    ("wed", "Reading", "Task", 3, 2, 30, "Read one chapter of the current nonfiction book before going to sleep tonight"),
    ("thu", "Composing", "Project", 9, 7, 75, "Write the closing section of the statement connecting future goals to the program"),
    ("thu", "Work", "Task", 8, 3, 40, "Send the finished monthly report to the manager before leaving for the holiday"),
    ("thu", "Work", "Task", 4, 2, 30, "Tidy the desk and organize digital folders so next week starts with less clutter"),
    ("thu", "Composing", "Task", 3, 2, 25, "Write short thank you notes to mentors who offered help during this past year"),
    ("fri", "Composing", "Task", 3, 4, 45, "Write down personal and academic goals for the new year with realistic first steps"),
    ("fri", "Reading", "Task", 2, 2, 40, "Enjoy a few chapters of a novel purely for rest with no note taking"),
    ("fri", "Meeting", "Task", 2, 1, 30, "Have a video call with family members to catch up and share holiday news"),
    ("sat", "Composing", "Project", 8, 8, 90, "Revise the full statement draft for flow, clarity and a consistent personal voice"),
    ("sat", "Meeting", "Task", 6, 4, 45, "Meet a trusted friend to get honest feedback on the revised statement draft"),
    ("sat", "Study", "Task", 5, 6, 60, "Summarize the key findings from recent articles into a one page study sheet"),
    ("sat", "Work", "Task", 4, 3, 30, "Gather transcripts and certificates into one clearly named folder for the application"),
    ("sun", "Composing", "Project", 7, 6, 60, "Apply the feedback to the statement and set a firm limit on further edits"),
    ("sun", "Reading", "Task", 5, 3, 30, "Proofread the statement aloud once to catch awkward phrasing and small typing mistakes"),
    ("sun", "Work", "Task", 6, 3, 30, "Plan the coming week by ranking priorities and blocking focused time on calendar"),
    ("sun", "Study", "Task", 4, 5, 45, "Preview the topics for next week's session and write down questions to ask"),
]
def generate_sample():
    for _n, (_day, _type, _scope, _urg, _diff, _mins, _desc) in enumerate(_AISHA, start=6):
        _due, _sleep, _context = _DAYS[_day]
        tasks.append(Task(
            id=f"P{_n:04d}", name="Aisha", profile="Perfectionist", desc=_desc,
            sleep=_sleep, urg=_urg, est_mins=_mins, due_date=_due,
            life_event_context=_context, assignment_scope=_scope,
            task_type=_type, difficulty=_diff))
    return tasks


if __name__ == "__main__":
    for t in tasks:
        print(t)