from frontend.checkpoint_legacy import PlannerApp
from install import install
from common.schemas import Profile

if __name__ =="__main__":
    me = Profile(id="P0001", name="Alex", profile="Student", sleep=7.0,
                     life_event_context="Normal Routine")
    PlannerApp(me).mainloop()

# from frontend.legacy.tools import TaskOverrideDialog
# from frontend.research.translate import CreateorDeleteTask
# from tkinter import messagebox, ttk,simpledialog
# from datetime import date, timedelta

# from common.schemas import Task  # change "task" to the module where Task is defined



# import tkinter as tk
# def due(days: int) -> date:
#     return date.today() + timedelta(days=days)
# first=Task(id="P0003", task_id=3, name="Capstone prototype",
#          desc="Build the first working prototype of the scheduler and connect it to the database",
#          sleep=5.5, urg=8, est_mins=300, due_date=due(3), is_completed=False,
#          life_event_context="Normal Routine", assignment_scope="Project",
#          difficulty=9, est_procrastination_mins=120)

# root=tk.Tk()
# root.withdraw() 
# def _suggest_tt_diff(desc: str):
#     if not desc or not desc.strip():
#         messagebox.showwarning("Warning", "Description was left blank.", parent=root)
#         return None

#     tasktype, difficulty = CreateorDeleteTask(first, 0.8).suggest(desc)
#     pred_diff_int = max(1, min(10, round(difficulty)))

#     # 1. Ask Yes/No instead of showinfo (which only has OK)
#     agreed = messagebox.askyesno(
#         "Confirm Prediction",
#         f"From the description, the model predicts:\n\n"
#         f"• Task Type: {tasktype}\n"
#         f"• Difficulty: {round(difficulty, 2)} (rounded: {pred_diff_int})\n\n"
#         f"Do you agree with this prediction?",
#         parent=root,
#     )

#     if agreed:
#         return tasktype, pred_diff_int

#     # 2. Only open the override input dialog if the user clicked "No"
#     dialog = TaskOverrideDialog(
#         parent=root,
#         predicted_type=tasktype,
#         predicted_diff=pred_diff_int,
#     )
#     return dialog.result


# if __name__ == "__main__":
#     result = _suggest_tt_diff(
#         "Synthesize findings from the last three quarters of academic research on distributed consensus algorithms into a comprehensive literature review, highlighting open problems in Byzantine fault tolerance and proposing a structured methodology for benchmarking latency trade-offs."
#     )
#     print("Final result:", result)
#     root.destroy()

# def _suggest_tt_diff(desc:str):
#         if not desc:
#             messagebox.showwarning("Warning", "Description was left blank.")
#         tasktype, difficulty=CreateorDeleteTask(first, 0.8).suggest(desc)
#         messagebox.askyesno("Success",f"From the description the model predicts the task type is {tasktype}, and difficulty is {round(difficulty,2)}")
#         pred_diff_int = max(1, min(10, round(difficulty)))
#         dialog = TaskOverrideDialog(
#             parent=root,
#             predicted_type=tasktype,
#             predicted_diff=pred_diff_int,
#         )
#         return dialog.result

# if __name__ =="__main__":
#     _suggest_tt_diff("Synthesize findings from the last three quarters of academic research on distributed consensus algorithms into a comprehensive literature review, highlighting open problems in Byzantine fault tolerance and proposing a structured methodology for benchmarking latency trade-offs.")