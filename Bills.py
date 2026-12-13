
import customtkinter as ctk
from datetime import date
from decimal import Decimal, InvalidOperation
from tkinter import messagebox

from ScrollableFrame import ScrollableFrame


def create_bills_tab(tabview, username, db_connection, refresh_home):

    tab = tabview.add("Bills")

    background = ("#EBEBEB", "#242424")
    card_color = ("#FFFFFF", "#343434")
    border_color = ("#B5B5B5", "#555555")
    text_color = ("#171717", "#FFFFFF")
    gray = ("#666666", "#B8B5BF")
    green = ("#228B22", "#00C853")
    red = ("#D32F2F", "#EF4444")

    # Create bills table
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            name TEXT NOT NULL,
            amount TEXT NOT NULL,
            due_date TEXT NOT NULL,
            category TEXT NOT NULL,
            transaction_id INTEGER
        )
    """)
    db_connection.commit()

    content = ScrollableFrame(tab, fg_color=background)
    content.pack(fill="both", expand=True)

    def label(parent, text, size=14, color=text_color, bold=False):
        font = ("Arial", size, "bold") if bold else ("Arial", size)
        return ctk.CTkLabel(parent, text=text, font=font, text_color=color)

    def money(amount):
        return f"${Decimal(str(amount)):,.2f}"

    def get_bills():
        return db_connection.execute("""
            SELECT id, name, amount, due_date, category, transaction_id
            FROM bills WHERE username = ?
            ORDER BY due_date
        """, (username,)).fetchall()

    def get_categories():
        categories = [
            "Housing", "Transportation", "Utilities",
            "Food", "Entertainment", "Shopping", "Other"
        ]

        budgets = db_connection.execute("""
            SELECT category FROM dashboard_budgets
            WHERE username = ?
        """, (username,)).fetchall()

        for budget in budgets:
            if budget[0] not in categories:
                categories.append(budget[0])

        return categories

    # Heading
    label(content, "Bills", 30, bold=True).pack(
        anchor="w", padx=15, pady=(10, 5)
    )

    label(content, "Manage your upcoming payments", 16, gray).pack(
        anchor="w", padx=15, pady=(0, 15)
    )

    # Summary boxes
    summary = ctk.CTkFrame(content, fg_color="transparent")
    summary.pack(fill="x", padx=10)

    def create_card(column, title, color):
        summary.grid_columnconfigure(column, weight=1, uniform="cards")

        card = ctk.CTkFrame(
            summary, fg_color=card_color,
            border_color=border_color, border_width=1,
            corner_radius=12
        )
        card.grid(row=0, column=column, padx=5, sticky="nsew")

        label(card, title, 15, gray).pack(
            anchor="w", padx=18, pady=(18, 5)
        )

        amount = label(card, "$0.00", 30, color, True)
        amount.pack(anchor="w", padx=18, pady=(5, 18))
        return amount

    total_label = create_card(0, "Total Bills", text_color)
    paid_label = create_card(1, "Paid", green)
    unpaid_label = create_card(2, "Unpaid", red)

    ctk.CTkFrame(content, height=1, fg_color=border_color).pack(
        fill="x", padx=15, pady=18
    )

    # Add or edit a bill
    def bill_form(bill=None):
        popup = ctk.CTkToplevel(tab)
        popup.title("Edit Bill" if bill else "Add Bill")
        popup.geometry("400x450")
        popup.transient(tab.winfo_toplevel())
        popup.grab_set()

        label(popup, "Edit Bill" if bill else "Add Bill", 20, bold=True).pack(
            pady=15
        )

        def entry(title, value=""):
            label(popup, title).pack()
            field = ctk.CTkEntry(popup, width=260)
            field.pack(pady=5)
            field.insert(0, str(value))
            return field

        name = entry("Bill Name", bill[1] if bill else "")
        amount = entry("Amount", bill[2] if bill else "")
        due = entry(
            "Due Date (YYYY-MM-DD)",
            bill[3] if bill else date.today().isoformat()
        )

        label(popup, "Category").pack()
        category = ctk.CTkOptionMenu(
            popup, values=get_categories(), width=260
        )
        category.pack(pady=5)
        category.set(bill[4] if bill else "Housing")

        error = label(popup, "", color=red)
        error.pack(pady=5)

        def save():
            try:
                cost = Decimal(amount.get())
                if not cost.is_finite() or cost <= 0:
                    raise ValueError
                if cost != cost.quantize(Decimal("0.01")):
                    raise ValueError

                due_date = date.fromisoformat(due.get()).isoformat()

                if not name.get().strip():
                    raise ValueError

            except (ValueError, InvalidOperation):
                error.configure(text="Enter a valid name, amount and date.")
                return

            values = (
                name.get().strip(), str(cost),
                due_date, category.get()
            )

            with db_connection:
                if bill:
                    db_connection.execute("""
                        UPDATE bills SET name = ?, amount = ?,
                        due_date = ?, category = ?
                        WHERE id = ? AND username = ?
                    """, values + (bill[0], username))

                    # Update the expense if the bill is already paid
                    if bill[5] is not None:
                        db_connection.execute("""
                            UPDATE transactions
                            SET description = ?, amount = ?, category = ?
                            WHERE id = ? AND username = ?
                        """, (
                            values[0], values[1], values[3],
                            bill[5], username
                        ))
                else:
                    db_connection.execute("""
                        INSERT INTO bills
                        (name, amount, due_date, category, username)
                        VALUES (?, ?, ?, ?, ?)
                    """, values + (username,))

            popup.destroy()
            refresh_bills()
            refresh_home()

        ctk.CTkButton(popup, text="Save Bill", command=save).pack(pady=15)

    # Mark a bill as paid or unpaid
    def toggle_paid(bill_id):
        with db_connection:
            bill = db_connection.execute("""
                SELECT id, name, amount, due_date, category, transaction_id
                FROM bills WHERE id = ? AND username = ?
            """, (bill_id, username)).fetchone()

            if bill is None:
                return

            if bill[5] is None:
                cursor = db_connection.execute("""
                    INSERT INTO transactions
                    (username, kind, transaction_date,
                     description, amount, category)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    username, "Expense", date.today().isoformat(),
                    bill[1], bill[2], bill[4]
                ))

                db_connection.execute("""
                    UPDATE bills SET transaction_id = ?
                    WHERE id = ? AND username = ?
                """, (cursor.lastrowid, bill_id, username))

            else:
                db_connection.execute("""
                    DELETE FROM transactions
                    WHERE id = ? AND username = ?
                """, (bill[5], username))

                db_connection.execute("""
                    UPDATE bills SET transaction_id = NULL
                    WHERE id = ? AND username = ?
                """, (bill_id, username))

        refresh_bills()
        refresh_home()

    # Delete a bill
    def delete_bill(bill):
        if not messagebox.askyesno(
            "Delete Bill", f"Delete {bill[1]}?",
            parent=tab.winfo_toplevel()
        ):
            return

        with db_connection:
            if bill[5] is not None:
                remove_expense = messagebox.askyesno(
                    "Remove Expense",
                    "Also remove this payment from Recent Transactions?",
                    parent=tab.winfo_toplevel()
                )

                if remove_expense:
                    db_connection.execute("""
                        DELETE FROM transactions
                        WHERE id = ? AND username = ?
                    """, (bill[5], username))

            db_connection.execute("""
                DELETE FROM bills WHERE id = ? AND username = ?
            """, (bill[0], username))

        refresh_bills()
        refresh_home()

    # Bills list
    header = ctk.CTkFrame(content, fg_color="transparent")
    header.pack(fill="x", padx=15)

    label(header, "Your Bills", 20, bold=True).pack(side="left")

    ctk.CTkButton(
        header, text="+ Add Bill", command=bill_form
    ).pack(side="right")

    bill_list = ctk.CTkFrame(content, fg_color="transparent")
    bill_list.pack(fill="x", padx=15, pady=10)

    def refresh_bills():
        for widget in bill_list.winfo_children():
            widget.destroy()

        bills = get_bills()
        total = Decimal("0.00")
        paid = Decimal("0.00")

        headers = ["Bill", "Due Date", "Amount", "Status", "Actions"]

        for column, title in enumerate(headers):
            bill_list.grid_columnconfigure(column, weight=1)
            label(bill_list, title, bold=True).grid(
                row=0, column=column, sticky="w", pady=10
            )

        if not bills:
            label(bill_list, "No bills added yet.", color=gray).grid(
                row=1, column=0, columnspan=5, sticky="w", pady=10
            )

        for index, bill in enumerate(bills):
            bill_id, name, amount, due, category, transaction_id = bill

            total += Decimal(str(amount))
            row = index * 2 + 2

            if transaction_id is not None:
                status = "Paid"
                color = green
                paid += Decimal(str(amount))
            elif date.fromisoformat(due) < date.today():
                status = "Overdue"
                color = red
            else:
                status = "Unpaid"
                color = gray

            ctk.CTkFrame(
                bill_list, height=1, fg_color=border_color
            ).grid(row=row - 1, column=0, columnspan=5, sticky="ew")

            values = [name, due, money(amount), status]

            for column, value in enumerate(values):
                label(
                    bill_list, value,
                    color=color if column == 3 else text_color
                ).grid(row=row, column=column, sticky="w", padx=3, pady=12)

            actions = ctk.CTkFrame(bill_list, fg_color="transparent")
            actions.grid(row=row, column=4, sticky="w")

            ctk.CTkButton(
                actions,
                text="Mark Unpaid" if transaction_id is not None else "Mark Paid",
                width=90,
                fg_color="#49976C",
                command=lambda i=bill_id: toggle_paid(i)
            ).pack(side="left", padx=3)

            ctk.CTkButton(
                actions, text="Edit", width=50,
                command=lambda b=bill: bill_form(b)
            ).pack(side="left", padx=3)

            ctk.CTkButton(
                actions, text="Delete", width=60,
                fg_color="#C62828", hover_color="#B71C1C",
                command=lambda b=bill: delete_bill(b)
            ).pack(side="left", padx=3)

        total_label.configure(text=money(total))
        paid_label.configure(text=money(paid))
        unpaid_label.configure(text=money(total - paid))

    refresh_bills()
    return refresh_bills
