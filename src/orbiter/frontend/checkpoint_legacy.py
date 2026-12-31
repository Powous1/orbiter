import json
import sqlite3
import threading
import warnings
import tkinter as tk
from contextlib import closing
from datetime import date, timedelta
from types import SimpleNamespace
from tkinter import messagebox, ttk,simpledialog

from tkcalendar import Calendar, DateEntry

from common.schemas import Profile, Task, ScheduledItem
from frontend.legacy.tools import TaskOverrideDialog
from backend.optimizer.historical.archae import findout
from frontend.research.translate import CreateorDeleteTask, TheSchedule, _get_db_path

INK, PAPER, BUSY = "#1f2a44", "#f7f9fc", "#2f6f6a"
MODELS = ["completion", "procrastination", "tasktype", "difficulty"]
SUBJECTS = ["History", "Statistics", "Biology", "Economics",
            "Psychology", "Literature", "Computing"]
# name, description, urgency, minutes, type, difficulty (one of each per subject)
ACTIVITIES = [
    ("essay draft", "Write a full draft of the {} essay and cite the main course sources", 8, 120, "Composing", 7),
    ("exam revision", "Review the {} lecture notes and work through practice questions for the exam", 9, 90, "Study", 8),
    ("chapter reading", "Read the assigned {} textbook chapter and note the main ideas for class", 5, 60, "Reading", 4),
    ("group meeting", "Meet the {} project group to divide remaining work and agree on deadlines", 6, 45, "Meeting", 2),
    ("problem sheet", "Finish the weekly {} problem sheet and check each answer before handing it in", 7, 30, "Work", 5),
]
# name, description, urgency, minutes, days until due, type, difficulty
# Due dates rotate through the next 7 days, so 5 samples are due on each day.
SAMPLES = [
    (f"{subject} {name}", desc.format(subject.lower()), urg, mins,
     (s * len(ACTIVITIES) + a) % 7 + 1, kind, diff)
    for s, subject in enumerate(SUBJECTS)
    for a, (name, desc, urg, mins, kind, diff) in enumerate(ACTIVITIES)
]

class PlannerApp(tk.Tk):
    def __init__(self, person):
        super().__init__()
        self.geometry("1100x700")
        self.configure(bg=PAPER)
        self.person = person
        self.pending = {}    # task_id -> Task waiting to be scheduled
        self.proposal = None
        self.sample_ids = set()  # preview only, never saved
        self.scheduler = TheSchedule(user_id=person.id)

        self.busy = False
        self.action_buttons = []  # disabled while a slow job runs

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=PAPER, foreground=INK)
        style.configure("Treeview", rowheight=26)

        self.status = tk.StringVar(value="Add a task to get started.")
        ttk.Label(self, textvariable=self.status, padding=8,
                  wraplength=1060).pack(side="bottom", fill="x")
        self.main_page = ttk.Frame(self)
        self.main_page.pack(fill="both", expand=True)
        self.data_page = ttk.Frame(self, padding=12)
        left = ttk.Frame(self.main_page, padding=12)
        left.pack(side="left", fill="y")
        right = ttk.Frame(self.main_page, padding=12)
        right.pack(side="right", fill="both", expand=True)
        self._build_form(left)
        self._build_schedule(right)
        self._build_data_page(self.data_page)
        self.load_plan()

    def report_callback_exception(self, exc, value, tb):
        """Tk calls this for any error a button or event did not catch."""
        self.status.set("That didn’t work.")
        messagebox.showerror("Something went wrong",
                             f"{exc.__name__}: {value}", parent=self)

    def _button(self, parent, **options):
        button = ttk.Button(parent, **options)
        self.action_buttons.append(button)
        return button

    # ---------- creating a task ----------
    def _confirm_prediction(self, tasktype, difficulty):
        """Return the accepted or corrected (type, difficulty), or None."""
        rounded = max(1, min(10, round(difficulty)))
        agreed = messagebox.askyesno(
            "Confirm Prediction",
            f"From the description, the model predicts:\n\n"
            f"• Task Type: {tasktype}\n"
            f"• Difficulty: {round(difficulty, 2)} (rounded: {rounded})\n\n"
            f"Do you agree with this prediction?",
            parent=self,
        )
        if agreed:
            return tasktype, rounded
        return TaskOverrideDialog(
            parent=self, predicted_type=tasktype, predicted_diff=rounded).result

    def create_task(self) -> None:
        try:
            name = self.name_in.get().strip()
            desc = self.desc_in.get("1.0", "end-1c").strip()
            if not name:
                raise ValueError("Enter a task name.")
            if len(desc.split()) < 12:
                raise ValueError("Write at least 12 words in the description.")
            threshold = float(self.skip_in.get())
            if not 0.0 <= threshold <= 0.99:
                raise ValueError("The completion chance limit must be from 0 to 0.99.")
            urg, mins = int(self.urg_in.get()), int(self.mins_in.get())
            if not 1 <= urg <= 10:
                raise ValueError("Urgency must be from 1 to 10.")
            if mins <= 0:
                raise ValueError("Estimated minutes must be more than 0.")
            form = dict(name=name, desc=desc, urg=urg, est_mins=mins,
                        due_date=self.due_in.get_date(),
                        assignment_scope=self.scope_in.get())
        except ValueError as exc:
            messagebox.showwarning("Check the form", str(exc), parent=self)
            return
        new_user = self.new_user.get()

        def predict():
            controller = CreateorDeleteTask(self.person, threshold, new_user)
            return controller, controller.suggest(desc)

        def confirm(result):
            controller, suggestion = result
            chosen = self._confirm_prediction(*suggestion)
            if chosen is None:
                self.status.set(f"“{name}” wasn’t added: you cancelled.")
                return
            self.type_in.set(chosen[0])
            self._save_task(controller, form, chosen, threshold)

        self.background(predict, confirm, "Reading the description…")

    def _save_task(self, controller, form, chosen, threshold):
        name = form["name"]
        task = Task(
            id=self.person.id, task_id=self.next_id(), sleep=self.person.sleep,
            is_completed=False, task_type=chosen[0], **form)

        def finish(result):
            if result is None:
                self.status.set(
                    f"“{name}” wasn’t added: its predicted chance of completion "
                    f"is below {threshold}.")
                return
            self.pending[result.task_id] = result
            self.refresh_queue()
            # Only clear the form if it still holds the task that was added
            if self.name_in.get().strip() == name:
                self.name_in.delete(0, "end")
                self.desc_in.delete("1.0", "end")
            self.status.set(f"Added “{name}”.")

        self.background(lambda: controller.task_maker(task, chosen),
                        finish, "Checking the task…")

    # ---------- sample tasks ----------
    def toggle_samples(self):
        if self.sample_ids:
            self._remove_samples()
            return
        new_user = self.new_user.get()
        first_id = self.next_id()

        def work():
            # A limit of 0 keeps every sample, whatever its predicted chance
            controller = CreateorDeleteTask(self.person, 0.0, new_user)
            made = []
            for i, (name, desc, urg, mins, days, kind, diff) in enumerate(SAMPLES):
                task = Task(
                    id=self.person.id, task_id=first_id + i, name=f"Sample: {name}",
                    desc=desc, sleep=self.person.sleep, urg=urg, est_mins=mins,
                    due_date=date.today() + timedelta(days=days),
                    is_completed=False, task_type=kind, assignment_scope="Task")
                made.append(controller.task_maker(task, (kind, diff)))
            return [t for t in made if t is not None]

        def finish(tasks):
            for task in tasks:
                self.pending[task.task_id] = task
                self.sample_ids.add(task.task_id)
            self.refresh_queue()
            if tasks:
                self.sample_btn.config(text="Remove sample tasks")
            self.status.set(f"Added {len(tasks)} sample tasks. Choose “Plan my week” "
                            "to see them scheduled. They won’t be saved.")

        self.background(work, finish, "Preparing sample tasks…")

    def _real_plan(self):
        """A copy of the plan without sample tasks."""
        days = [{**day, "scheduled": [i for i in day["scheduled"]
                                      if i.task.task_id not in self.sample_ids]}
                for day in (self.proposal or {}).get("days", [])]
        unscheduled = [t for t in (self.proposal or {}).get("unscheduled", [])
                       if t.task_id not in self.sample_ids]
        return {**(self.proposal or {}), "days": days, "unscheduled": unscheduled}

    def _remove_samples(self):
        real = self._real_plan()
        had_samples = self.proposal is not None and real != self.proposal
        unapproved = str(self.approve_btn.cget("state")) == "normal"
        for task_id in self.sample_ids:
            self.pending.pop(task_id, None)
        self.sample_ids.clear()
        self.refresh_queue()
        self.sample_btn.config(text="Add sample tasks")
        self.status.set("Sample tasks removed.")
        if not had_samples:
            return
        self.approve_btn.config(state="disabled")
        self.cal.calevent_remove("all")
        if unapproved or not any(d["scheduled"] for d in real["days"]):
            # An unapproved plan was built around the samples, so plan again
            self.load_plan()
            self.status.set("Sample tasks removed.")
        else:
            self.show_plan(real)
            self.approve_btn.config(state="disabled")
            self.status.set("Sample tasks removed.")

    # ---------- saved schedule ----------
    def _plan_path(self):
        return _get_db_path(db_name=f"approved_plan_{self.person.id}.json")

    def _read_saved_plan(self):
        path = self._plan_path()
        if not path.exists():
            return {"days": [], "unscheduled": []}
        days = json.loads(path.read_text(encoding="utf-8"))["days"]
        for day in days:
            day["date"] = date.fromisoformat(day["date"])
            day["scheduled"] = [SimpleNamespace(
                time_range=item["time_range"],
                break_after_mins=item["break_after_mins"],
                task=SimpleNamespace(**{
                    **item["task"],
                    "due_date": date.fromisoformat(item["task"]["due_date"])}))
                for item in day["scheduled"]]
        return {"days": days, "unscheduled": []}

    def _write_plan(self, plan):
        days = [{
            "date": day["date"].isoformat(),
            "status": day["status"],
            "free_slots": day["free_slots"],
            "scheduled": [{
                "time_range": item.time_range,
                "break_after_mins": item.break_after_mins,
                "task": {"task_id": item.task.task_id, "name": item.task.name,
                         "due_date": item.task.due_date.isoformat(),
                         "is_completed": bool(item.task.is_completed)},
            } for item in day["scheduled"]],
        } for day in plan["days"]]
        path = self._plan_path()
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({"days": days}, default=int), encoding="utf-8")
        temp.replace(path)  # a crash mid-write can't damage the old file

    @staticmethod
    def _merge_plans(old, new):
        """Add the new plan to the old one, keeping earlier approved tasks."""
        moved = {i.task.task_id for d in new["days"] for i in d["scheduled"]}
        cutoff = date.today() - timedelta(days=7)
        days = {d["date"]: {**d, "scheduled": [
                    i for i in d["scheduled"] if i.task.task_id not in moved]}
                for d in old["days"] if d["date"] >= cutoff}
        for day in new["days"]:
            kept = days.get(day["date"], {}).get("scheduled", [])
            days[day["date"]] = {**day, "scheduled": sorted(
                kept + day["scheduled"], key=lambda i: i.time_range)}
        return {"days": [days[d] for d in sorted(days)],
                "unscheduled": new["unscheduled"]}

    def load_plan(self):
        """Show the saved schedule, or an empty calendar if there is none."""
        try:
            plan = self._read_saved_plan()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.status.set(f"Couldn’t load your saved schedule: {exc}")
            plan = {"days": [], "unscheduled": []}
        else:
            if plan["days"]:
                self.status.set("Loaded your saved schedule.")
        self.proposal = plan if plan["days"] else None
        self.approve_btn.config(state="disabled")
        dates = self._draw_calendar()
        if dates:
            upcoming = [d for d in dates if d >= date.today()]
            first = upcoming[0] if upcoming else dates[-1]
            self.cal.selection_set(first)
            self.cal.see(first)
        self.show_day()

    def _draw_calendar(self):
        """Mark the planned days and return their dates."""
        self.cal.calevent_remove("all")
        dates = []
        for day in (self.proposal or {}).get("days", []):
            if day["scheduled"]:
                dates.append(day["date"])
                self.cal.calevent_create(
                    day["date"], f"{len(day['scheduled'])} tasks", "plan")
        return dates

    # ---------- layout ----------
    def _build_form(self, box):
        def row(label, widget):
            ttk.Label(box, text=label).pack(anchor="w", pady=(2, 0))
            widget.pack(fill="x")
            return widget

        self.name_in = row("Task name", ttk.Entry(box, width=34))
        self.desc_in = row("Description (at least 12 words)",
                           tk.Text(box, width=34, height=4, wrap="word"))
        self.due_in = row("Due date", DateEntry(
            box, date_pattern="yyyy-mm-dd", mindate=date.today()))
        self.urg_in = row("Urgency (1 to 10)", ttk.Spinbox(box, from_=1, to=10))
        self.mins_in = row("Estimated minutes",
                           ttk.Spinbox(box, from_=5, to=600, increment=5))
        self.type_in = row("Type (predicted when you create)", ttk.Combobox(box, state="readonly", values=[
            "Work", "Study", "Reading", "Meeting", "Composing"]))
        self.scope_in = row("Scope", ttk.Combobox(
            box, state="readonly", values=["Task", "Project"]))
        self.skip_in = row("Skip if completion chance is below",
                           ttk.Spinbox(box, from_=0.0, to=0.99, increment=0.05))
        self.urg_in.set(5)
        self.mins_in.set(60)
        self.scope_in.set("Task")
        self.skip_in.set(0.8)

        self.new_user = tk.BooleanVar(value=False)
        ttk.Checkbutton(box, text="New user (use starter data)",
                        variable=self.new_user).pack(anchor="w", pady=(2, 0))
        self._button(box, text="Create task",
                     command=self.create_task).pack(fill="x", pady=6)
        ttk.Label(box, text="Waiting to be scheduled").pack(anchor="w")
        self.queue = tk.Listbox(box, height=3)
        self.queue.pack(fill="both", expand=True)
        self._button(box, text="Delete selected", command=self.delete).pack(fill="x")

    def _build_schedule(self, box):
        bar = ttk.Frame(box)
        bar.pack(fill="x")
        ttk.Label(bar, text="History (months)").pack(side="left")
        self.months_in = ttk.Spinbox(bar, from_=1, to=24, width=4)
        self.months_in.pack(side="left", padx=6)
        ttk.Label(bar, text="Threshold").pack(side="left")
        self.thresh_in = ttk.Spinbox(bar, from_=0, to=100, width=4)
        self.thresh_in.pack(side="left", padx=6)
        self.months_in.set(3)
        self.thresh_in.set(2)
        self.make_btn = self._button(bar, text="Plan my week", command=self.plan)
        self.make_btn.pack(side="left", padx=6)
        self.approve_btn = self._button(bar, text="Approve plan",
                                      command=self.approve, state="disabled")
        self.approve_btn.pack(side="left")
        ttk.Button(bar, text="Data and models",
                   command=self.show_data_page).pack(side="right")

        self.cal = Calendar(box, selectmode="day", date_pattern="yyyy-mm-dd",
                            background=INK, foreground="white",
                            selectbackground="#c2571a")
        self.cal.pack(fill="both", expand=True, pady=10)
        self.cal.tag_config("plan", background=BUSY, foreground="white")
        self.cal.bind("<<CalendarSelected>>", lambda e: self.show_day())

        self.day_title = ttk.Label(box, font=("TkDefaultFont", 12, "bold"))
        self.day_title.pack(anchor="w")
        self.agenda = ttk.Treeview(box, columns=("time", "task", "due", "brk"),
                                   show="headings", height=8)
        for col, text, width in (("time", "Time", 110), ("task", "Task", 320),
                                 ("due", "Due", 100), ("brk", "Break after", 90)):
            self.agenda.heading(col, text=text)
            self.agenda.column(col, width=width)
        self.agenda.pack(fill="both", expand=True)
        actions = ttk.Frame(box)
        actions.pack(fill="x")
        self.sample_btn = self._button(actions, text="Add sample tasks",
                                       command=self.toggle_samples)
        self.sample_btn.pack(side="left")
        self._button(actions, text="Mark selected done",
                     command=self.done).pack(side="right")

    def _build_data_page(self, box):
        top = ttk.Frame(box)
        top.pack(fill="x")
        ttk.Button(top, text="Back to planner",
                   command=self.show_main_page).pack(side="left")
        ttk.Label(top, text="History (months)").pack(side="left", padx=(16, 0))
        self.data_months_in = ttk.Spinbox(top, from_=1, to=120, width=4)
        self.data_months_in.pack(side="left", padx=6)
        self.data_months_in.set(12)
        ttk.Label(top, text="User ID (blank for everyone)").pack(side="left")
        self.user_in = ttk.Entry(top, width=12)
        self.user_in.pack(side="left", padx=6)
        self.user_in.insert(0, self.person.id)
        self._button(top, text="Run report", command=self.run_report).pack(side="left")

        self.ratio_text = tk.StringVar()
        ttk.Label(box, textvariable=self.ratio_text, wraplength=1060,
                  font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=(10, 4))

        picker = ttk.Frame(box)
        picker.pack(fill="x")
        ttk.Label(picker, text="Summary table").pack(side="left")
        self.table_in = ttk.Combobox(picker, state="readonly", width=48)
        self.table_in.pack(side="left", padx=6)
        self.table_in.bind("<<ComboboxSelected>>", lambda e: self.show_table())

        retrain = ttk.Frame(box)
        retrain.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Label(retrain, text="Retrain a model").pack(side="left")
        self.model_in = ttk.Combobox(retrain, state="readonly",
                                     values=MODELS, width=18)
        self.model_in.pack(side="left", padx=6)
        self.model_in.set(MODELS[0])
        self._button(retrain, text="Find a new model",
                     command=self.retrain_model).pack(side="left")
        ttk.Label(retrain, text="You review it before anything is approved."
                  ).pack(side="left", padx=8)

        self.notes = tk.Text(box, height=6, wrap="word", state="disabled")
        self.notes.pack(side="bottom", fill="x", pady=(8, 0))

        grid = ttk.Frame(box)
        grid.pack(fill="both", expand=True, pady=(8, 0))
        grid.rowconfigure(0, weight=1)
        grid.columnconfigure(0, weight=1)
        self.table = ttk.Treeview(grid, show="headings", height=8)
        ys = ttk.Scrollbar(grid, orient="vertical", command=self.table.yview)
        xs = ttk.Scrollbar(grid, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        self.tables = {}

    def show_data_page(self):
        self.main_page.pack_forget()
        self.data_page.pack(fill="both", expand=True)

    def show_main_page(self):
        self.data_page.pack_forget()
        self.main_page.pack(fill="both", expand=True)

    def _set_notes(self, text):
        self.notes.config(state="normal")
        self.notes.delete("1.0", "end")
        self.notes.insert("1.0", text)
        self.notes.config(state="disabled")

    def run_report(self):
        try:
            months = int(self.data_months_in.get())
            if months <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Check the settings",
                                   "Months must be a whole number above 0.", parent=self)
            return
        user_id = self.user_in.get().strip() or None

        # Clear old results so they are never shown beside new settings
        self.tables = {}
        self.table_in.config(values=[])
        self.table_in.set("")
        self.ratio_text.set("")
        self._set_notes("")
        self.show_table()

        def work():
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                finder = findout(months=months)
                # findout() drops user_id when no dataframe is passed, so set it here
                finder.user_id = user_id
                rows = finder.filterdf(months, user_id)
                report = None if rows.empty else finder.reportit()
            notes = [str(w.message) for w in caught if "rows have" in str(w.message)]
            return report, len(rows), notes

        self.background(work, self.show_report, "Running the report…")

    def show_report(self, result):
        report, count, notes = result
        if report is None:
            self.ratio_text.set("No records match these settings.")
            self._set_notes("\n".join(
                notes + ["Try more months, or check the user ID."]))
            self.status.set("The report is empty.")
            return

        def ratio(value):
            note = " (may be the default: under 5 usable records)" if value == 1.2 else ""
            return f"{value:.2f}{note}"

        self.ratio_text.set(
            f"{count} records. Actual ÷ estimated time: minutes "
            f"{ratio(report.min_delay)}, days {ratio(report.day_delay)}")
        self.tables = {f"{group}: {metric}": frame for (group, metric), frame
                       in report.reporting.tables.items()}
        skipped = [f"Skipped {group}: {metric}. {why}" for (group, metric), why
                   in report.reporting.skipped.items()]
        self._set_notes("\n".join(notes + skipped))
        self.table_in.config(values=list(self.tables))
        if self.tables:
            self.table_in.current(0)
        self.show_table()
        self.status.set("Report ready." if self.tables
                        else "No summary tables could be built. See the notes.")

    def show_table(self):
        self.table.delete(*self.table.get_children())
        self.table["columns"] = ()
        frame = self.tables.get(self.table_in.get())
        if frame is None:
            return
        flat = frame.reset_index()
        columns = [f"c{i}" for i in range(len(flat.columns))]
        self.table["columns"] = columns
        for column, title in zip(columns, flat.columns):
            self.table.heading(column, text=str(title))
            self.table.column(column, width=180, minwidth=100)
        for row in flat.itertuples(index=False):
            self.table.insert("", "end", values=[
                f"{v:.2f}" if isinstance(v, float) else str(v) for v in row])
        if flat.empty:
            self.status.set("That table has no rows.")

    # ---------- retraining ----------
    def retrain_model(self):
        model, new_user = self.model_in.get(), self.new_user.get()

        def work():
            controller = CreateorDeleteTask(self.person, 0.8, new_user)
            return controller, controller.retrain_prediction_model(model, new_user)

        self.background(work, lambda r: self.review_model(model, *r),
                        f"Searching for a new {model} model. This can take a while…")

    def review_model(self, model, controller, candidate):
        if candidate is None:
            self.status.set("The search returned no model to approve.")
            return
        window = tk.Toplevel(self, bg=PAPER)
        window.title(f"Review the new {model} model")
        window.transient(self)
        text = tk.Text(window, width=90, height=22, wrap="word")
        parts = candidate if isinstance(candidate, (tuple, list)) else [candidate]
        text.insert("1.0", "\n\n".join(
            f"Result {i}\n{part}" for i, part in enumerate(parts, 1)))
        text.config(state="disabled")

        def discard():
            window.destroy()
            self.status.set("New model not approved.")

        def approve():
            window.destroy()
            self.background(
                lambda: controller.approve_model(candidate),
                lambda _: self.status.set(f"Approved the new {model} model."),
                "Approving the model…")

        bar = ttk.Frame(window, padding=8)
        bar.pack(side="bottom", fill="x")
        ttk.Button(bar, text="Discard", command=discard).pack(side="right")
        ttk.Button(bar, text="Approve model",
                   command=approve).pack(side="right", padx=8)
        text.pack(fill="both", expand=True)
        window.protocol("WM_DELETE_WINDOW", discard)
        window.wait_visibility()
        window.grab_set()
        self.status.set("Review the new model.")

    # ---------- helpers ----------
    def background(self, work, on_done, message):
        """Run slow model or solver calls without freezing the window."""
        if self.busy:
            return
        self.busy = True
        states = [(b, str(b.cget("state"))) for b in self.action_buttons]
        for button, _ in states:
            button.config(state="disabled")
        self.status.set(message)
        self.config(cursor="watch")
        result = {}

        def target():
            try:
                result["value"] = work()
            except Exception as exc:
                result["error"] = exc

        thread = threading.Thread(target=target, daemon=True)
        thread.start()

        def poll():
            if thread.is_alive():
                self.after(100, poll)
                return
            self.config(cursor="")
            self.busy = False
            for button, state in states:
                button.config(state=state)
            if "error" in result:
                self.status.set("That didn’t work. Fix the problem and try again.")
                error = result["error"]
                messagebox.showerror("Something went wrong",
                                     f"{type(error).__name__}: {error}", parent=self)
            else:
                on_done(result["value"])
        poll()

    def next_id(self):
        highest = max(self.pending, default=0)
        try:
            with closing(sqlite3.connect(_get_db_path())) as conn:
                saved = conn.execute("SELECT MAX(task_id) FROM tasks").fetchone()[0]
            highest = max(highest, saved or 0)
        except sqlite3.OperationalError:
            pass  # nothing saved yet
        return highest + 1

    def refresh_queue(self):
        self.queue.delete(0, "end")
        for t in self.pending.values():
            self.queue.insert("end", f"{t.name} (due {t.due_date:%d %b})")

    # ---------- actions ----------
    def plan(self):
        if not self.pending:
            messagebox.showinfo("No tasks", "Add a task first.")
            return
        try:
            months, threshold = int(self.months_in.get()), int(self.thresh_in.get())
        except ValueError:
            messagebox.showwarning("Check the settings", "Use whole numbers.")
            return
        tasks = list(self.pending.values())
        self.approve_btn.config(state="disabled")
        self.background(
            lambda: self.scheduler.make_schedule(months, threshold, tasks),
            self.show_plan, "Planning your week…")

    def show_plan(self, proposal):
        self.proposal = proposal
        first = next(iter(self._draw_calendar()), None)
        if first:
            self.cal.selection_set(first)
            self.cal.see(first)
        if any(day["scheduled"] for day in self._real_plan()["days"]):
            self.approve_btn.config(state="normal")
        self.show_day()
        left = ", ".join(t.name for t in proposal["unscheduled"])
        self.status.set(f"Didn’t fit: {left}" if left else "Everything fits.")

    def show_day(self):
        picked = self.cal.selection_get()
        if not picked:
            return
        self.agenda.delete(*self.agenda.get_children())
        day = next((d for d in (self.proposal or {}).get("days", [])
                    if d["date"] == picked), None)
        free = ", ".join(
            f"{ScheduledItem._fmt(a)} to {ScheduledItem._fmt(b)}"
            for a, b in day["free_slots"]) if day else ""
        note = f"free {free}" if free else "nothing planned"
        if day and day["status"] == "unknown":
            note = "the planner ran out of time"
        self.day_title.config(text=f"{picked:%A %d %B}: {note}")
        for item in (day["scheduled"] if day else []):
            t = item.task
            self.agenda.insert("", "end", iid=str(t.task_id), values=(
                item.time_range, ("✓ " if t.is_completed else "") + t.name,
                f"{t.due_date:%d %b}", f"{item.break_after_mins} min"))

    def approve(self):
        try:
            saved = self.scheduler.approve(self._real_plan())
        except Exception as exc:
            messagebox.showerror("Couldn’t save the plan", str(exc))
            return
        for t in saved:
            self.pending.pop(t.task_id, None)
        try:
            plan = self._merge_plans(self._read_saved_plan(), self._real_plan())
            self._write_plan(plan)
            # Show everything approved, plus any samples still being previewed
            self.proposal = self._merge_plans(plan, self.proposal)
            self._draw_calendar()
            self.show_day()
        except Exception as exc:
            messagebox.showerror(
                "Schedule not saved for next time",
                f"The tasks were saved, but the schedule file wasn’t: {exc}",
                parent=self)
            self.approve_btn.config(state="disabled")
            self.refresh_queue()
            return
        self.refresh_queue()
        self.approve_btn.config(state="disabled")
        note = " Sample tasks weren’t saved." if self.sample_ids else ""
        self.status.set(f"Plan approved: {len(saved)} tasks saved.{note}")

    def done(self):
        for iid in self.agenda.selection():
            if int(iid) in self.sample_ids:
                self.status.set("Sample tasks aren’t saved, so they can’t be marked done.")
                continue
            if not self.scheduler.mark_completed(int(iid)):
                self.status.set("Approve the plan before marking tasks done.")
                return
            for day in self.proposal["days"]:
                for item in day["scheduled"]:
                    if item.task.task_id == int(iid):
                        item.task.is_completed = True
            self.status.set("Marked as done.")
            saved = self._read_saved_plan()
            for day in saved["days"]:
                for item in day["scheduled"]:
                    if item.task.task_id == int(iid):
                        item.task.is_completed = True
            if saved["days"]:
                self._write_plan(saved)
        self.show_day()

    def delete(self):
        picked = self.queue.curselection()
        if not picked:
            self.status.set("Select a waiting task to delete.")
            return
        task_id = list(self.pending)[picked[0]]
        new_user = self.new_user.get()

        def work():
            try:
                CreateorDeleteTask(self.person, 0.8, new_user).delete_task(task_id)
            except sqlite3.OperationalError as exc:
                if "no such table" not in str(exc):
                    raise  # "no such table" only means nothing is saved yet

        def finish(_):
            self.pending.pop(task_id, None)
            self.refresh_queue()
            self._drop_plan_with(task_id)
            self.sample_ids.discard(task_id)
            if not self.sample_ids:
                self.sample_btn.config(text="Add sample tasks")
            self.status.set("Task deleted.")

        self.background(work, finish, "Deleting the task…")

    def _drop_plan_with(self, task_id):
        """Discard an unapproved plan that still holds a deleted task."""
        planned = any(item.task.task_id == task_id
                      for day in (self.proposal or {}).get("days", [])
                      for item in day["scheduled"])
        if planned:
            self.load_plan()


if __name__ == "__main__":
    # Adjust to match how your Profile class is built.
    me = Profile(id="P0001", name="Alex", profile="Student", sleep=7.0,
                 life_event_context="Normal Routine")
    PlannerApp(me).mainloop()