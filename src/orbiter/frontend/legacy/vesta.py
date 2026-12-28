import tkinter as tk
from tkinter import ttk, messagebox


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Multi-Page App")
        self.geometry("450x300")
        self.current_user = None  # Shared state across pages

        # Container frame that holds all stacked pages
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Initialize all pages and stack them in the exact same grid cell
        self.frames = {}
        for PageClass in (LoginPage, DashboardPage, SettingsPage, ReportsPage):
            page_name = PageClass.__name__
            frame = PageClass(parent=container, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        # Start on the LoginPage
        self.show_frame("LoginPage")

    def show_frame(self, page_name):
        """Bring the requested page to the top and trigger any refresh logic."""
        frame = self.frames[page_name]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.tkraise()


class LoginPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # Center content inside a wrapper frame
        box = ttk.Frame(self, padding=20)
        box.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(box, text="Sign In", font=("Segoe UI", 16, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 15)
        )

        ttk.Label(box, text="Username:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.username_entry = ttk.Entry(box, width=22)
        self.username_entry.grid(row=1, column=1, pady=5)

        ttk.Label(box, text="Password:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.password_entry = ttk.Entry(box, width=22, show="*")
        self.password_entry.grid(row=2, column=1, pady=5)

        # Allow pressing Enter to log in
        self.password_entry.bind("<Return>", lambda event: self.attempt_login())

        ttk.Button(box, text="Login", command=self.attempt_login).grid(
            row=3, column=0, columnspan=2, pady=(15, 0), sticky="ew"
        )

    def attempt_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        # Replace with real credential check (e.g., SQLite / hashed password)
        if username == "admin" and password == "1234":
            self.controller.current_user = username
            self.password_entry.delete(0, tk.END)  # Clear password on success
            self.controller.show_frame("DashboardPage")
        else:
            messagebox.showerror("Login Failed", "Invalid credentials.\n(Hint: admin / 1234)")


class DashboardPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=20)
        self.controller = controller

        self.welcome_label = ttk.Label(self, text="", font=("Segoe UI", 14, "bold"))
        self.welcome_label.pack(pady=(10, 20))

        # Navigation buttons to other pages
        nav_frame = ttk.Frame(self)
        nav_frame.pack(pady=10)

        ttk.Button(
            nav_frame,
            text="Go to Reports",
            width=18,
            command=lambda: controller.show_frame("ReportsPage"),
        ).pack(pady=5)

        ttk.Button(
            nav_frame,
            text="Go to Settings",
            width=18,
            command=lambda: controller.show_frame("SettingsPage"),
        ).pack(pady=5)

        ttk.Separator(self, orient="horizontal").pack(fill="x", pady=20)

        ttk.Button(self, text="Log Out", command=self.logout).pack()

    def on_show(self):
        """Runs every time DashboardPage is brought to the front."""
        self.welcome_label.config(text=f"Welcome, {self.controller.current_user}!")

    def logout(self):
        self.controller.current_user = None
        self.controller.show_frame("LoginPage")


class ReportsPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=20)
        self.controller = controller

        ttk.Label(self, text="Reports Page", font=("Segoe UI", 14, "bold")).pack(pady=10)
        ttk.Label(self, text="View analytics, tables, or exported data here.").pack(pady=10)

        ttk.Button(
            self,
            text="← Back to Dashboard",
            command=lambda: controller.show_frame("DashboardPage"),
        ).pack(pady=20)


class SettingsPage(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, padding=20)
        self.controller = controller

        ttk.Label(self, text="Settings Page", font=("Segoe UI", 14, "bold")).pack(pady=10)
        ttk.Label(self, text="Configure app preferences here.").pack(pady=10)

        ttk.Button(
            self,
            text="← Back to Dashboard",
            command=lambda: controller.show_frame("DashboardPage"),
        ).pack(pady=20)


if __name__ == "__main__":
    app = App()
    app.mainloop()
