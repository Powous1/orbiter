import tkinter as tk
from tkcalendar import Calendar

root = tk.Tk()
root.title("Pick a Deadline")
root.minsize(320, 300)



cal = Calendar(root, selectmode="day", date_pattern="yyyy-mm-dd")
cal.pack(fill="both", expand=True, padx=20, pady=(20, 10))

def get_selected_date():
    print("Selected deadline:", cal.selection_get())

btn = tk.Button(
    root,
    text="Confirm Date",
    command=get_selected_date,
    bg="#2563eb",
    fg="white",
)
btn.pack(pady=(0, 20))

last_size = (0, 0)

def on_resize(event):
    if event.widget is not root:
        return

    global last_size
    if abs(event.width - last_size[0]) < 20 and abs(event.height - last_size[1]) < 20:
        return
    last_size = (event.width, event.height)

    scale = min(event.width / 50, event.height / 40)
    cal_font_size = max(9, min(22, int(scale)))
    btn_font_size = max(10, min(18, int(scale * 0.9)))

    # Only 'font' is needed—it scales headers, month title, and day cells together
    cal.configure(font=("Arial", cal_font_size))
    btn.configure(font=("Arial", btn_font_size, "bold"))
    btn.pack_configure(
        ipadx=max(10, int(scale * 1.4)),
        ipady=max(4, int(scale * 0.5)),
    )

root.bind("<Configure>", on_resize)
root.mainloop()



# import tkinter as tk
# from tkinter import ttk
# from tkcalendar import Calendar


# class App(tk.Tk):
#     def __init__(self):
#         super().__init__()
#         self.title("Task Scheduler")
#         self.geometry("650x420")

#         # Shared state: selected date and sample tasks (replace with SQLite query)
#         self.selected_date = None
#         self.tasks_by_date = {
#             "2026-12-28": [
#                 {"name": "Finish Tkinter UI", "project": "App", "est_mins": 60},
#                 {"name": "Review SQLite schema", "project": "Backend", "est_mins": 30},
#             ],
#             "2026-12-29": [
#                 {"name": "Test scheduler constraints", "project": "Core", "est_mins": 90},
#             ],
#         }

#         container = ttk.Frame(self)
#         container.pack(fill="both", expand=True)
#         container.grid_rowconfigure(0, weight=1)
#         container.grid_columnconfigure(0, weight=1)

#         self.frames = {}
#         for PageClass in (CalendarPage, DaySchedulePage):
#             frame = PageClass(parent=container, controller=self)
#             self.frames[PageClass.__name__] = frame
#             frame.grid(row=0, column=0, sticky="nsew")

#         self.show_frame("CalendarPage")

#     def show_frame(self, page_name):
#         frame = self.frames[page_name]
#         if hasattr(frame, "on_show"):
#             frame.on_show()
#         frame.tkraise()


# class CalendarPage(ttk.Frame):
#     def __init__(self, parent, controller):
#         super().__init__(parent, padding=20)
#         self.controller = controller

#         ttk.Label(self, text="Select a Date to View Schedule", font=("Segoe UI", 14, "bold")).pack(
#             pady=(0, 10)
#         )

#         # date_pattern="yyyy-mm-dd" ensures get_date() matches standard ISO date strings
#         self.cal = Calendar(
#             self,
#             selectmode="day",
#             date_pattern="yyyy-mm-dd",
#             font=("Segoe UI", 11),
#         )
#         self.cal.pack(fill="both", expand=True, pady=10)

#         # Highlight dates that already have scheduled tasks
#         self.highlight_busy_dates()

#         # Trigger navigation automatically when a user clicks a date
#         self.cal.bind("<<CalendarSelected>>", self.open_date_schedule)

#     def highlight_busy_dates(self):
#         self.cal.tag_config("has_tasks", background="#d0e8ff", foreground="#003366")
#         for date_str, tasks in self.controller.tasks_by_date.items():
#             if tasks:
#                 # calevent_create expects a datetime.date object
#                 from datetime import date
#                 y, m, d = map(int, date_str.split("-"))
#                 self.cal.calevent_create(date(y, m, d), "Tasks scheduled", "has_tasks")

#     def open_date_schedule(self, event=None):
#         self.controller.selected_date = self.cal.get_date()
#         self.controller.show_frame("DaySchedulePage")


# class DaySchedulePage(ttk.Frame):
#     def __init__(self, parent, controller):
#         super().__init__(parent, padding=20)
#         self.controller = controller

#         header = ttk.Frame(self)
#         header.pack(fill="x", pady=(0, 10))

#         ttk.Button(
#             header,
#             text="← Back to Calendar",
#             command=lambda: controller.show_frame("CalendarPage"),
#         ).pack(side="left")

#         self.title_label = ttk.Label(header, text="", font=("Segoe UI", 14, "bold"))
#         self.title_label.pack(side="left", padx=15)

#         # Table to display tasks scheduled on that date
#         columns = ("name", "project", "est_mins")
#         self.tree = ttk.Treeview(self, columns=columns, show="headings", height=10)
#         self.tree.heading("name", text="Task")
#         self.tree.heading("project", text="Project")
#         self.tree.heading("est_mins", text="Est. Minutes")

#         self.tree.column("name", width=280)
#         self.tree.column("project", width=140)
#         self.tree.column("est_mins", width=100, anchor="center")
#         self.tree.pack(fill="both", expand=True, pady=10)

#     def on_show(self):
#         selected = self.controller.selected_date
#         self.title_label.config(text=f"Schedule for {selected}")

#         # Clear old rows
#         for row in self.tree.get_children():
#             self.tree.delete(row)

#         # Load tasks for the clicked date (swap this dict lookup for a SQLite SELECT)
#         tasks = self.controller.tasks_by_date.get(selected, [])
#         if not tasks:
#             self.tree.insert("", "end", values=("No tasks scheduled", "-", "-"))
#         else:
#             for t in tasks:
#                 self.tree.insert("", "end", values=(t["name"], t["project"], t["est_mins"]))


# if __name__ == "__main__":
#     app = App()
#     app.mainloop()
