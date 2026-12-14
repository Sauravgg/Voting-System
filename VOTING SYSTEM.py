"""Tkinter interface for the local SQLite voting-system demo."""
import tkinter as tk
from tkinter import messagebox, ttk

from voting_store import AlreadyVotedError, VotingStore


class VotingApplication:
    def __init__(self, root):
        self.root = root
        self.root.title("Voting Management System")
        self.root.geometry("480x420")
        self.root.minsize(380, 340)
        self.store = VotingStore()
        self.voter_id = None
        self.username = ""
        self.show_login()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def heading(self, title, subtitle=None):
        ttk.Label(self.root, text=title, font=("Segoe UI", 20, "bold")).pack(pady=(22, 6))
        if subtitle:
            ttk.Label(self.root, text=subtitle, wraplength=400, justify="center").pack(pady=(0, 14))

    def show_login(self):
        self.clear()
        self.heading("Welcome to the Voting System", "Sign in to cast your vote. Each registered account can vote once.")
        form = ttk.Frame(self.root, padding=20)
        form.pack(fill="x")
        ttk.Label(form, text="Username").pack(anchor="w")
        username = ttk.Entry(form)
        username.pack(fill="x", pady=(4, 12))
        ttk.Label(form, text="Password").pack(anchor="w")
        password = ttk.Entry(form, show="•")
        password.pack(fill="x", pady=(4, 16))

        def login():
            voter_id = self.store.authenticate(username.get(), password.get())
            if voter_id is None:
                messagebox.showerror("Sign in failed", "Username or password is incorrect.", parent=self.root)
                return
            self.voter_id = voter_id
            self.username = username.get().strip()
            self.show_voting()

        ttk.Button(form, text="Sign in", command=login).pack(fill="x")
        ttk.Button(form, text="Create voter account", command=self.show_register).pack(fill="x", pady=(8, 0))
        ttk.Button(self.root, text="View current results", command=self.show_results).pack(pady=6)
        ttk.Label(self.root, text="Local demonstration only — not suitable for official elections.",
                  foreground="#9b2c2c", wraplength=420).pack(side="bottom", pady=14)

    def show_register(self):
        self.clear()
        self.heading("Create voter account", "Choose a username and a password of at least 8 characters.")
        form = ttk.Frame(self.root, padding=20)
        form.pack(fill="x")
        ttk.Label(form, text="Username").pack(anchor="w")
        username = ttk.Entry(form)
        username.pack(fill="x", pady=(4, 10))
        ttk.Label(form, text="Password").pack(anchor="w")
        password = ttk.Entry(form, show="•")
        password.pack(fill="x", pady=(4, 10))
        ttk.Label(form, text="Confirm password").pack(anchor="w")
        confirm = ttk.Entry(form, show="•")
        confirm.pack(fill="x", pady=(4, 16))

        def register():
            if password.get() != confirm.get():
                messagebox.showerror("Registration failed", "The passwords do not match.", parent=self.root)
                return
            try:
                self.voter_id = self.store.register(username.get(), password.get())
                self.username = username.get().strip()
            except ValueError as exc:
                messagebox.showerror("Registration failed", str(exc), parent=self.root)
                return
            messagebox.showinfo("Account created", "Your voter account is ready.", parent=self.root)
            self.show_voting()

        ttk.Button(form, text="Create account", command=register).pack(fill="x")
        ttk.Button(form, text="Back to sign in", command=self.show_login).pack(fill="x", pady=(8, 0))

    def show_voting(self):
        self.clear()
        if self.store.has_voted(self.voter_id):
            self.heading("Vote already recorded", f"Welcome back, {self.username}. This account has already voted.")
            ttk.Label(self.root, text="The system does not allow a second vote from the same account.").pack(pady=10)
            ttk.Button(self.root, text="View results", command=self.show_results).pack(pady=8)
            ttk.Button(self.root, text="Sign out", command=self.show_login).pack()
            return

        self.heading("Cast your vote", f"Signed in as {self.username}. Select one candidate.")
        for candidate_id, candidate_name in self.store.candidates():
            ttk.Button(
                self.root,
                text=candidate_name,
                command=lambda selected=candidate_id, name=candidate_name: self.confirm_vote(selected, name),
            ).pack(fill="x", padx=60, pady=8)
        ttk.Button(self.root, text="Sign out", command=self.show_login).pack(pady=18)

    def confirm_vote(self, candidate_id, candidate_name):
        confirmed = messagebox.askyesno(
            "Confirm vote",
            f"Submit your vote for {candidate_name}? This action cannot be undone.",
            parent=self.root,
        )
        if not confirmed:
            return
        try:
            self.store.cast_vote(self.voter_id, candidate_id)
        except AlreadyVotedError as exc:
            messagebox.showerror("Vote not recorded", str(exc), parent=self.root)
            self.show_voting()
            return
        messagebox.showinfo("Vote submitted", "Your vote has been recorded.", parent=self.root)
        self.show_results()

    def show_results(self):
        self.clear()
        self.heading("Voting Results", "Current totals stored in this application's local database.")
        for candidate_name, count in self.store.results():
            ttk.Label(self.root, text=f"{candidate_name}: {count} vote(s)",
                      font=("Segoe UI", 13)).pack(pady=7)
        ttk.Button(self.root, text="Back", command=self.show_voting if self.voter_id else self.show_login).pack(pady=18)
        ttk.Label(self.root, text="Results are visible in this local demo and are not independently audited.",
                  foreground="#9b2c2c", wraplength=420).pack(side="bottom", pady=12)


if __name__ == "__main__":
    window = tk.Tk()
    VotingApplication(window)
    window.mainloop()
