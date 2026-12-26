# import tkinter as tk
# from tkinter import ttk
# import pandas as pd

# def show_df_popup(df, title="DataFrame Viewer"):
#     root = tk.Tk()
#     root.title(title)
#     root.geometry("600x300")

#     frame = ttk.Frame(root)
#     frame.pack(fill="both", expand=True)

#     # Set up Treeview with DataFrame columns
#     tree = ttk.Treeview(frame, columns=list(df.columns), show="headings")
    
#     # Add scrollbars
#     vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
#     hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
#     tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

#     # Configure column headers and widths
#     for col in df.columns:
#         tree.heading(col, text=col)
#         tree.column(col, width=120, anchor="center")

#     # Insert rows
#     for row in df.itertuples(index=False):
#         tree.insert("", "end", values=list(row))

#     # Grid layout for proper scrollbar alignment
#     tree.grid(row=0, column=0, sticky="nsew")
#     vsb.grid(row=0, column=1, sticky="ns")
#     hsb.grid(row=1, column=0, sticky="ew")

#     frame.grid_rowconfigure(0, weight=1)
#     frame.grid_columnconfigure(0, weight=1)

#     root.mainloop()

# # Example usage
# df = pd.DataFrame({"Feature": [f"col_{i}" for i in range(50)], "Importance": [i * 0.02 for i in range(50)]})
# show_df_popup(df)


import tkinter as tk
from tkinter import ttk

def prompt_inputs(defaults: dict) -> dict | None:
    result = None
    root = tk.Tk()
    root.title("Confirm or Override")
    root.resizable(False, False)

    # 1. Text Entry (pre-filled)
    tk.Label(root, text="Name:").grid(row=0, column=0, padx=10, pady=6, sticky="e")
    name_var = tk.StringVar(value=defaults.get("name", ""))
    tk.Entry(root, textvariable=name_var, width=25).grid(row=0, column=1, padx=10, pady=6)

    # 2. Dropdown Selection
    tk.Label(root, text="Category:").grid(row=1, column=0, padx=10, pady=6, sticky="e")
    cat_var = tk.StringVar(value=defaults.get("category", "Option A"))
    combo = ttk.Combobox(
        root,
        textvariable=cat_var,
        values=["Option A", "Option B", "Option C"],
        state="readonly",  # Prevents typing invalid choices
        width=22
    )
    combo.grid(row=1, column=1, padx=10, pady=6)

    # 3. Numeric / Slider or Spinbox
    tk.Label(root, text="Level (1–5):").grid(row=2, column=0, padx=10, pady=6, sticky="e")
    level_var = tk.IntVar(value=defaults.get("level", 3))
    tk.Spinbox(root, from_=1, to=5, textvariable=level_var, width=23).grid(row=2, column=1, padx=10, pady=6)

    # Submit & Cancel handlers
    def on_submit(event=None):
        nonlocal result
        result = {
            "name": name_var.get(),
            "category": cat_var.get(),
            "level": level_var.get(),
        }
        root.destroy()

    def on_cancel():
        root.destroy()

    btn_frame = tk.Frame(root)
    btn_frame.grid(row=3, column=0, columnspan=2, pady=10)
    tk.Button(btn_frame, text="Confirm", command=on_submit, width=10).pack(side="left", padx=5)
    tk.Button(btn_frame, text="Cancel", command=on_cancel, width=10).pack(side="left", padx=5)

    # Allow pressing Enter to submit
    root.bind("<Return>", on_submit)
    root.mainloop()
    return result

# Example usage
user_choices = prompt_inputs({"name": "Item 1", "category": "Option B", "level": 4})
print("Returned:", user_choices)
