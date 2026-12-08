import customtkinter as ctk
from datetime import date
from decimal import Decimal, InvalidOperation
import sqlite3


def create_goals_tab(
    tabview: ctk.CTkTabview,
    username: str,
    db_connection: sqlite3.Connection,
) -> ctk.CTkFrame:
    goals_tab = tabview.add("Goals")
    goals = [
        (row[0], row[1], Decimal(row[2]), date.fromisoformat(row[3]))
        for row in db_connection.execute(
            "SELECT id, name, target_amount, due_date "
            "FROM goals WHERE username = ? ORDER BY id DESC",
            (username,),
        )
    ]

    ctk.CTkLabel(goals_tab, text="Savings Goals", font=("Arial", 20)).pack(pady=(15, 5))

    form = ctk.CTkFrame(goals_tab, fg_color="transparent")
    form.pack(fill="x", padx=20, pady=10)

    name_entry = ctk.CTkEntry(form, placeholder_text="Goal name")
    name_entry.pack(fill="x", pady=4)
    amount_entry = ctk.CTkEntry(form, placeholder_text="Target amount (e.g. 500.00)")
    amount_entry.pack(fill="x", pady=4)
    due_date_entry = ctk.CTkEntry(form, placeholder_text="Due date (YYYY-MM-DD)")
    due_date_entry.pack(fill="x", pady=4)

    status_label = ctk.CTkLabel(goals_tab, text="")
    status_label.pack(pady=4)
    goal_list = ctk.CTkScrollableFrame(goals_tab)
    goal_list.pack(fill="both", expand=True, padx=20, pady=(5, 15))

    def remove_goal(index: int) -> None:
        goal_id, _, _, _ = goals[index]
        try:
            cursor = db_connection.execute(
                "DELETE FROM goals WHERE id = ? AND username = ?",
                (goal_id, username),
            )
            if cursor.rowcount != 1:
                db_connection.rollback()
                status_label.configure(text="Could not find that goal to remove.", text_color="red")
                return
            db_connection.commit()
        except sqlite3.Error as error:
            db_connection.rollback()
            status_label.configure(text=f"Could not remove goal: {error}", text_color="red")
            return

        del goals[index]
        render_goals()

    def render_goals() -> None:
        for child in goal_list.winfo_children():
            child.destroy()

        for index, (_, name, amount, due_date) in enumerate(goals):
            row = ctk.CTkFrame(goal_list)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(
                row,
                text=f"{name}  |  ${amount:,.2f}  |  Due {due_date.isoformat()}",
                anchor="w",
            ).pack(side="left", fill="x", expand=True, padx=10, pady=5)
            ctk.CTkButton(
                row,
                text="Remove",
                width=75,
                command=lambda selected_index=index: remove_goal(selected_index),
            ).pack(side="right", padx=5, pady=5)

    def add_goal() -> None:
        name = name_entry.get().strip()
        if not name:
            status_label.configure(text="Enter a goal name.", text_color="red")
            return

        try:
            amount = Decimal(amount_entry.get().strip())
            rounded_amount = amount.quantize(Decimal("0.01"))
            if not amount.is_finite() or amount <= 0 or amount != rounded_amount:
                raise ValueError
        except (InvalidOperation, ValueError):
            status_label.configure(
                text="Enter a positive target amount with up to two decimal places.",
                text_color="red",
            )
            return

        date_text = due_date_entry.get().strip()
        try:
            due_date = date.fromisoformat(date_text)
            if due_date.isoformat() != date_text:
                raise ValueError
        except ValueError:
            status_label.configure(
                text="Enter a valid due date in YYYY-MM-DD format.",
                text_color="red",
            )
            return

        try:
            cursor = db_connection.execute(
                "INSERT INTO goals (username, name, target_amount, due_date) "
                "VALUES (?, ?, ?, ?)",
                (username, name, str(rounded_amount), due_date.isoformat()),
            )
            db_connection.commit()
        except sqlite3.Error as error:
            db_connection.rollback()
            status_label.configure(text=f"Could not save goal: {error}", text_color="red")
            return

        goals.insert(0, (cursor.lastrowid, name, rounded_amount, due_date))
        render_goals()
        for entry in (name_entry, amount_entry, due_date_entry):
            entry.delete(0, ctk.END)
        status_label.configure(text="Goal added.", text_color="green")

    ctk.CTkButton(form, text="Add Goal", command=add_goal).pack(pady=(8, 2))
    render_goals()
    return goals_tab
