# import tkinter as tk
# from tkinter import ttk, messagebox


# class App(tk.Tk):
#     def __init__(self):
#         super().__init__()
#         self.title("Multi-Page App")
#         self.geometry("450x300")
#         self.current_user = None  # Shared state across pages

#         # Container frame that holds all stacked pages
#         container = ttk.Frame(self)
#         container.pack(fill="both", expand=True)
#         container.grid_rowconfigure(0, weight=1)
#         container.grid_columnconfigure(0, weight=1)

#         # Initialize all pages and stack them in the exact same grid cell
#         self.frames = {}
#         for PageClass in (LoginPage, DashboardPage, SettingsPage, ReportsPage):
#             page_name = PageClass.__name__
#             frame = PageClass(parent=container, controller=self)
#             self.frames[page_name] = frame
#             frame.grid(row=0, column=0, sticky="nsew")

#         # Start on the LoginPage
#         self.show_frame("LoginPage")

#     def show_frame(self, page_name):
#         """Bring the requested page to the top and trigger any refresh logic."""
#         frame = self.frames[page_name]
#         if hasattr(frame, "on_show"):
#             frame.on_show()
#         frame.tkraise()


# class LoginPage(ttk.Frame):
#     def __init__(self, parent, controller):
#         super().__init__(parent)
#         self.controller = controller

#         # Center content inside a wrapper frame
#         box = ttk.Frame(self, padding=20)
#         box.place(relx=0.5, rely=0.5, anchor="center")

#         ttk.Label(box, text="Sign In", font=("Segoe UI", 16, "bold")).grid(
#             row=0, column=0, columnspan=2, pady=(0, 15)
#         )

#         ttk.Label(box, text="Username:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
#         self.username_entry = ttk.Entry(box, width=22)
#         self.username_entry.grid(row=1, column=1, pady=5)

#         ttk.Label(box, text="Password:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
#         self.password_entry = ttk.Entry(box, width=22, show="*")
#         self.password_entry.grid(row=2, column=1, pady=5)

#         # Allow pressing Enter to log in
#         self.password_entry.bind("<Return>", lambda event: self.attempt_login())

#         ttk.Button(box, text="Login", command=self.attempt_login).grid(
#             row=3, column=0, columnspan=2, pady=(15, 0), sticky="ew"
#         )

#     def attempt_login(self):
#         username = self.username_entry.get().strip()
#         password = self.password_entry.get()

#         # Replace with real credential check (e.g., SQLite / hashed password)
#         if username == "admin" and password == "1234":
#             self.controller.current_user = username
#             self.password_entry.delete(0, tk.END)  # Clear password on success
#             self.controller.show_frame("DashboardPage")
#         else:
#             messagebox.showerror("Login Failed", "Invalid credentials.\n(Hint: admin / 1234)")


# class DashboardPage(ttk.Frame):
#     def __init__(self, parent, controller):
#         super().__init__(parent, padding=20)
#         self.controller = controller

#         self.welcome_label = ttk.Label(self, text="", font=("Segoe UI", 14, "bold"))
#         self.welcome_label.pack(pady=(10, 20))

#         # Navigation buttons to other pages
#         nav_frame = ttk.Frame(self)
#         nav_frame.pack(pady=10)

#         ttk.Button(
#             nav_frame,
#             text="Go to Reports",
#             width=18,
#             command=lambda: controller.show_frame("ReportsPage"),
#         ).pack(pady=5)

#         ttk.Button(
#             nav_frame,
#             text="Go to Settings",
#             width=18,
#             command=lambda: controller.show_frame("SettingsPage"),
#         ).pack(pady=5)

#         ttk.Separator(self, orient="horizontal").pack(fill="x", pady=20)

#         ttk.Button(self, text="Log Out", command=self.logout).pack()

#     def on_show(self):
#         """Runs every time DashboardPage is brought to the front."""
#         self.welcome_label.config(text=f"Welcome, {self.controller.current_user}!")

#     def logout(self):
#         self.controller.current_user = None
#         self.controller.show_frame("LoginPage")


# class ReportsPage(ttk.Frame):
#     def __init__(self, parent, controller):
#         super().__init__(parent, padding=20)
#         self.controller = controller

#         ttk.Label(self, text="Reports Page", font=("Segoe UI", 14, "bold")).pack(pady=10)
#         ttk.Label(self, text="View analytics, tables, or exported data here.").pack(pady=10)

#         ttk.Button(
#             self,
#             text="← Back to Dashboard",
#             command=lambda: controller.show_frame("DashboardPage"),
#         ).pack(pady=20)


# class SettingsPage(ttk.Frame):
#     def __init__(self, parent, controller):
#         super().__init__(parent, padding=20)
#         self.controller = controller

#         ttk.Label(self, text="Settings Page", font=("Segoe UI", 14, "bold")).pack(pady=10)
#         ttk.Label(self, text="Configure app preferences here.").pack(pady=10)

#         ttk.Button(
#             self,
#             text="← Back to Dashboard",
#             command=lambda: controller.show_frame("DashboardPage"),
#         ).pack(pady=20)


# if __name__ == "__main__":
#     app = App()
#     app.mainloop()


import sqlite3
import threading
import tkinter as tk
from contextlib import closing
from datetime import date
from tkinter import messagebox, ttk

from tkcalendar import Calendar, DateEntry

from common.schemas import Profile, Task, ScheduledItem
from frontend.research.translate import CreateorDeleteTask, TheSchedule, _get_db_path

INK, PAPER, BUSY = "#1f2a44", "#f7f9fc", "#2f6f6a"


class PlannerApp(tk.Tk):
    def __init__(self, person):
        super().__init__()
        self.geometry("1100x700")
        self.configure(bg=PAPER)
        self.person = person
        self.pending = {}    # task_id -> Task waiting to be scheduled
        self.proposal = None
        self.scheduler = TheSchedule(user_id=person.id)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=PAPER, foreground=INK)
        style.configure("Treeview", rowheight=26)

        self.status = tk.StringVar(value="Add a task to get started.")
        ttk.Label(self, textvariable=self.status, padding=8,
                  wraplength=1060).pack(side="bottom", fill="x")
        left = ttk.Frame(self, padding=12)
        left.pack(side="left", fill="y")
        right = ttk.Frame(self, padding=12)
        right.pack(side="right", fill="both", expand=True)
        self._build_form(left)
        self._build_schedule(right)

    # ---------- layout ----------
    def _build_form(self, box):
        def row(label, widget):
            ttk.Label(box, text=label).pack(anchor="w", pady=(6, 0))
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
        self.type_in = row("Type", ttk.Combobox(box, state="readonly", values=[
            "Work", "Study", "Reading", "Meeting", "Composing"]))
        self.scope_in = row("Scope", ttk.Combobox(
            box, state="readonly", values=["Task", "Project"]))
        self.skip_in = row("Skip if completion likelihood reaches",
                           ttk.Spinbox(box, from_=0.0, to=0.99, increment=0.05))
        self.urg_in.set(5)
        self.mins_in.set(60)
        self.type_in.set("Work")
        self.scope_in.set("Task")
        self.skip_in.set(0.8)
        ttk.Button(box, text="Add task", command=self.add_task).pack(fill="x", pady=10)

        ttk.Label(box, text="Waiting to be scheduled").pack(anchor="w")
        self.queue = tk.Listbox(box, height=6)
        self.queue.pack(fill="both", expand=True)
        ttk.Button(box, text="Delete selected", command=self.delete).pack(fill="x")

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
        self.thresh_in.set(15)
        self.make_btn = ttk.Button(bar, text="Plan my week", command=self.plan)
        self.make_btn.pack(side="left", padx=6)
        self.approve_btn = ttk.Button(bar, text="Approve plan",
                                      command=self.approve, state="disabled")
        self.approve_btn.pack(side="left")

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
        ttk.Button(box, text="Mark selected done", command=self.done).pack(anchor="e")

    # ---------- helpers ----------
    def background(self, work, on_done, message):
        """Run slow model or solver calls without freezing the window."""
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
            self.make_btn.config(state="normal")
            if "error" in result:
                self.status.set("That didn’t work. Fix the problem and try again.")
                messagebox.showerror("Something went wrong", str(result["error"]))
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
    def add_task(self):
        try:
            desc = self.desc_in.get("1.0", "end").strip()
            name = self.name_in.get().strip()
            if not name:
                raise ValueError("Enter a task name.")
            if len(desc.split()) < 12:
                raise ValueError("Write at least 12 words in the description.")
            controller = CreateorDeleteTask(self.person, float(self.skip_in.get()))
            task = Task(
                id=self.person.id, task_id=self.next_id(), name=name, desc=desc,
                sleep=self.person.sleep, urg=int(self.urg_in.get()),
                est_mins=int(self.mins_in.get()), due_date=self.due_in.get_date(),
                is_completed=False, task_type=self.type_in.get(),
                assignment_scope=self.scope_in.get())
        except Exception as exc:
            messagebox.showwarning("Check the form", str(exc))
            return

        def work():
            return controller.task_maker(task, controller.suggest(desc))

        def finish(result):
            if result is None:
                self.status.set(f"“{name}” wasn’t added: you’re likely to finish it anyway.")
                return
            self.pending[result.task_id] = result
            self.refresh_queue()
            self.name_in.delete(0, "end")
            self.desc_in.delete("1.0", "end")
            self.status.set(f"Added “{name}”.")

        self.background(work, finish, "Checking the task…")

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
        self.make_btn.config(state="disabled")
        self.approve_btn.config(state="disabled")
        self.background(
            lambda: self.scheduler.make_schedule(months, threshold, tasks),
            self.show_plan, "Planning your week…")

    def show_plan(self, proposal):
        self.proposal = proposal
        self.cal.calevent_remove("all")
        first = None
        for day in proposal["days"]:
            if day["scheduled"]:
                first = first or day["date"]
                self.cal.calevent_create(
                    day["date"], f"{len(day['scheduled'])} tasks", "plan")
        if first:
            self.cal.selection_set(first)
            self.cal.see(first)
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
            saved = self.scheduler.approve(self.proposal)
        except Exception as exc:
            messagebox.showerror("Couldn’t save the plan", str(exc))
            return
        for t in saved:
            self.pending.pop(t.task_id, None)
        self.refresh_queue()
        self.approve_btn.config(state="disabled")
        self.status.set(f"Plan approved: {len(saved)} tasks saved.")

    def done(self):
        for iid in self.agenda.selection():
            if not self.scheduler.mark_completed(int(iid)):
                self.status.set("Approve the plan before marking tasks done.")
                return
            for day in self.proposal["days"]:
                for item in day["scheduled"]:
                    if item.task.task_id == int(iid):
                        item.task.is_completed = True
            self.status.set("Marked as done.")
        self.show_day()

    def delete(self):
        picked = self.queue.curselection()
        if not picked:
            self.status.set("Select a waiting task to delete.")
            return
        task_id = list(self.pending)[picked[0]]
        try:
            CreateorDeleteTask(self.person, 0.8).delete_task(task_id)
        except sqlite3.OperationalError:
            pass  # not saved yet
        del self.pending[task_id]
        self.refresh_queue()
        self.status.set("Task deleted.")


if __name__ == "__main__":
    # Adjust to match how your Profile class is built.
    me = Profile(id="P0001", name="Alex", profile="Student", sleep=7.0,
                 life_event_context="Normal Routine")
    PlannerApp(me).mainloop()