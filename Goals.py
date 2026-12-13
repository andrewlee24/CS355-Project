import customtkinter as ctk
from datetime import date
from decimal import Decimal, InvalidOperation
import sqlite3

from ScrollableFrame import ScrollableFrame


def create_goals_tab(
    tabview: ctk.CTkTabview,
    username: str,
    db_connection: sqlite3.Connection,
) -> ctk.CTkFrame:
    goals_tab = tabview.add("Goals")
    background = ("#EBEBEB", "#242424")
    card_color = ("#FFFFFF", "#343434")
    border_color = ("#B5B5B5", "#555555")
    text_color = ("#171717", "#FFFFFF")
    gray = ("#666666", "#B8B5BF")
    green = ("#228B22", "#00C853")
    red = ("#D32F2F", "#EF4444")

    goals = [
        (
            row[0],
            row[1],
            Decimal(row[2]),
            Decimal(row[3]),
            date.fromisoformat(row[4]),
        )
        for row in db_connection.execute(
            "SELECT id, name, target_amount, progress_amount, due_date "
            "FROM goals WHERE username = ? ORDER BY id DESC",
            (username,),
        )
    ]
    editing_goal_id = None

    content = ScrollableFrame(goals_tab, fg_color=background)
    content.pack(fill="both", expand=True)

    ctk.CTkLabel(content, text="Goals", font=("Arial", 30, "bold")).pack(
        anchor="w", padx=15, pady=(10, 5)
    )
    ctk.CTkLabel(
        content,
        text="Create and track your savings goals",
        font=("Arial", 16),
        text_color=gray,
    ).pack(anchor="w", padx=15, pady=(0, 15))

    form = ctk.CTkFrame(
        content,
        fg_color=card_color,
        border_color=border_color,
        border_width=1,
        corner_radius=12,
    )
    form.pack(fill="x", padx=15, pady=(0, 10))

    name_entry = ctk.CTkEntry(form, placeholder_text="Goal name")
    name_entry.pack(fill="x", padx=15, pady=(15, 4))
    amount_entry = ctk.CTkEntry(form, placeholder_text="Target amount (e.g. 500.00)")
    amount_entry.pack(fill="x", padx=15, pady=4)
    due_date_entry = ctk.CTkEntry(form, placeholder_text="Due date (YYYY-MM-DD)")
    due_date_entry.pack(fill="x", padx=15, pady=4)

    form_buttons = ctk.CTkFrame(form, fg_color="transparent")
    form_buttons.pack(pady=(8, 15))
    save_button = ctk.CTkButton(form_buttons, text="Add Goal")
    save_button.pack(side="left", padx=4)
    cancel_button = ctk.CTkButton(form_buttons, text="Cancel", command=lambda: cancel_edit())
    cancel_button.pack(side="left", padx=4)
    cancel_button.pack_forget()

    status_label = ctk.CTkLabel(content, text="", text_color=gray)
    status_label.pack(pady=4)
    ctk.CTkFrame(content, height=1, fg_color=border_color).pack(
        fill="x", padx=15, pady=12
    )
    goal_list = ctk.CTkFrame(content, fg_color="transparent")
    goal_list.pack(fill="x", padx=15, pady=(0, 15))

    def reset_form() -> None:
        for entry in (name_entry, amount_entry, due_date_entry):
            entry.delete(0, ctk.END)
        save_button.configure(text="Add Goal")
        cancel_button.pack_forget()

    def cancel_edit() -> None:
        nonlocal editing_goal_id
        editing_goal_id = None
        reset_form()
        status_label.configure(text="")

    def remove_goal(index: int) -> None:
        nonlocal editing_goal_id
        goal_id = goals[index][0]
        try:
            cursor = db_connection.execute(
                "DELETE FROM goals WHERE id = ? AND username = ?",
                (goal_id, username),
            )
            if cursor.rowcount != 1:
                db_connection.rollback()
                status_label.configure(text="Could not find that goal to remove.", text_color=red)
                return
            db_connection.commit()
        except sqlite3.Error as error:
            db_connection.rollback()
            status_label.configure(text=f"Could not remove goal: {error}", text_color=red)
            return

        del goals[index]
        if editing_goal_id == goal_id:
            editing_goal_id = None
            reset_form()
        render_goals()

    def edit_goal(index: int) -> None:
        nonlocal editing_goal_id
        goal_id, name, target, _, due_date = goals[index]
        editing_goal_id = goal_id
        name_entry.delete(0, ctk.END)
        name_entry.insert(0, name)
        amount_entry.delete(0, ctk.END)
        amount_entry.insert(0, f"{target:.2f}")
        due_date_entry.delete(0, ctk.END)
        due_date_entry.insert(0, due_date.isoformat())
        save_button.configure(text="Save Changes")
        cancel_button.pack(side="left", padx=4)
        status_label.configure(text="Edit the goal details, then save.", text_color=gray)

    def subtract_progress(index: int, amount_entry_for_goal: ctk.CTkEntry) -> None:
        try:
            amount = Decimal(amount_entry_for_goal.get().strip())
            rounded_amount = amount.quantize(Decimal("0.01"))
            if not amount.is_finite() or amount <= 0 or amount != rounded_amount:
                raise ValueError
        except (InvalidOperation, ValueError):
            status_label.configure(
                text="Enter a positive amount with up to two decimal places.",
                text_color=red,
            )
            return

        goal_id, _, target, progress, _ = goals[index]
        remaining = target - progress
        if amount > remaining:
            status_label.configure(
                text=f"Amount exceeds the remaining ${remaining:,.2f}.",
                text_color=red,
            )
            return

        updated_progress = progress + rounded_amount
        try:
            cursor = db_connection.execute(
                "UPDATE goals SET progress_amount = ? WHERE id = ? AND username = ?",
                (str(updated_progress), goal_id, username),
            )
            if cursor.rowcount != 1:
                db_connection.rollback()
                status_label.configure(text="Could not find that goal to update.", text_color=red)
                return
            db_connection.commit()
        except sqlite3.Error as error:
            db_connection.rollback()
            status_label.configure(text=f"Could not update goal progress: {error}", text_color=red)
            return

        goals[index] = (*goals[index][:3], updated_progress, goals[index][4])
        render_goals()
        status_label.configure(
            text=f"Progress updated. ${target - updated_progress:,.2f} remaining.",
            text_color=green,
        )

    def render_goals() -> None:
        for child in goal_list.winfo_children():
            child.destroy()

        columns = ("Goal", "Target", "Progress", "Remaining", "Due date")
        column_weights = (4, 2, 2, 2, 3)
        header = ctk.CTkFrame(goal_list, fg_color="transparent")
        header.pack(fill="x", pady=(0, 3))
        for column, (title, weight) in enumerate(zip(columns, column_weights)):
            header.grid_columnconfigure(column, weight=weight)
            ctk.CTkLabel(header, text=title, anchor="w", text_color=gray).grid(
                row=0, column=column, sticky="ew", padx=4, pady=3
            )

        for index, (_, name, target, progress, due_date) in enumerate(goals):
            row = ctk.CTkFrame(
                goal_list,
                fg_color=card_color,
                border_color=border_color,
                border_width=1,
                corner_radius=12,
            )
            row.pack(fill="x", pady=4)
            values = (
                name,
                f"${target:,.2f}",
                f"${progress:,.2f}",
                f"${target - progress:,.2f}",
                due_date.isoformat(),
            )
            for column, (value, weight) in enumerate(zip(values, column_weights)):
                row.grid_columnconfigure(column, weight=weight)
                ctk.CTkLabel(row, text=value, anchor="w", text_color=text_color).grid(
                    row=0, column=column, sticky="ew", padx=4, pady=5
                )

            controls = ctk.CTkFrame(row, fg_color="transparent")
            controls.grid(row=1, column=0, columnspan=len(columns), sticky="ew", padx=4, pady=(0, 6))
            progress_entry = ctk.CTkEntry(
                controls, width=145, placeholder_text="Amount to subtract"
            )
            progress_entry.pack(side="left", padx=(4, 5))
            ctk.CTkButton(
                controls,
                text="Subtract",
                width=80,
                command=lambda selected_index=index, entry=progress_entry: subtract_progress(
                    selected_index, entry
                ),
            ).pack(side="left", padx=4)
            ctk.CTkButton(
                controls,
                text="Edit",
                width=65,
                command=lambda selected_index=index: edit_goal(selected_index),
            ).pack(side="right", padx=(4, 0))
            ctk.CTkButton(
                controls,
                text="Remove",
                width=75,
                fg_color="#C62828",
                hover_color="#B71C1C",
                command=lambda selected_index=index: remove_goal(selected_index),
            ).pack(side="right", padx=4)

    def save_goal() -> None:
        nonlocal editing_goal_id
        name = name_entry.get().strip()
        if not name:
            status_label.configure(text="Enter a goal name.", text_color=red)
            return

        try:
            target = Decimal(amount_entry.get().strip())
            rounded_target = target.quantize(Decimal("0.01"))
            if not target.is_finite() or target <= 0 or target != rounded_target:
                raise ValueError
        except (InvalidOperation, ValueError):
            status_label.configure(
                text="Enter a positive target amount with up to two decimal places.",
                text_color=red,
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
                text_color=red,
            )
            return

        if editing_goal_id is None:
            try:
                cursor = db_connection.execute(
                    "INSERT INTO goals "
                    "(username, name, target_amount, due_date, progress_amount) "
                    "VALUES (?, ?, ?, ?, '0.00')",
                    (username, name, str(rounded_target), due_date.isoformat()),
                )
                db_connection.commit()
            except sqlite3.Error as error:
                db_connection.rollback()
                status_label.configure(text=f"Could not save goal: {error}", text_color=red)
                return

            goals.insert(0, (cursor.lastrowid, name, rounded_target, Decimal("0.00"), due_date))
            success_message = "Goal added."
        else:
            goal_index = next(
                (index for index, goal in enumerate(goals) if goal[0] == editing_goal_id),
                None,
            )
            if goal_index is None:
                status_label.configure(text="Could not find that goal to edit.", text_color=red)
                return

            goal_id, _, _, progress, _ = goals[goal_index]
            if rounded_target < progress:
                status_label.configure(
                    text="Target amount cannot be less than saved progress.",
                    text_color=red,
                )
                return

            try:
                cursor = db_connection.execute(
                    "UPDATE goals SET name = ?, target_amount = ?, due_date = ? "
                    "WHERE id = ? AND username = ?",
                    (name, str(rounded_target), due_date.isoformat(), goal_id, username),
                )
                if cursor.rowcount != 1:
                    db_connection.rollback()
                    status_label.configure(text="Could not find that goal to edit.", text_color=red)
                    return
                db_connection.commit()
            except sqlite3.Error as error:
                db_connection.rollback()
                status_label.configure(text=f"Could not save goal changes: {error}", text_color=red)
                return

            goals[goal_index] = (goal_id, name, rounded_target, progress, due_date)
            success_message = "Goal updated."

        editing_goal_id = None
        reset_form()
        render_goals()
        status_label.configure(text=success_message, text_color=green)

    save_button.configure(command=save_goal)
    render_goals()
    return goals_tab
