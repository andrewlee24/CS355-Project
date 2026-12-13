
import customtkinter as ctk
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from tkinter import messagebox
import sqlite3

from Goals import create_goals_tab
from Bills import create_bills_tab
from PaycheckCalendar import create_paycheck_calendar_tab
from Reports import create_reports_tab
from ScrollableFrame import ScrollableFrame


def show_dashboard(parent, username, db_connection):

    # Colors
    background = ("#EBEBEB", "#242424")
    card_color = ("#FFFFFF", "#343434")
    border_color = ("#B5B5B5", "#555555")
    text_color = ("#171717", "#FFFFFF")
    gray = ("#666666", "#B8B5BF")
    green = ("#228B22", "#00C853")
    red = ("#D32F2F", "#EF4444")

    dashboard = ctk.CTkToplevel(parent)
    dashboard.title("Budget Dashboard")
    dashboard.geometry("1000x850")
    dashboard.minsize(800, 650)
    dashboard.configure(fg_color=background)

    # Database setup
    columns = db_connection.execute(
        "PRAGMA table_info(transactions)"
    ).fetchall()

    if "category" not in [column[1] for column in columns]:
        db_connection.execute(
            "ALTER TABLE transactions ADD COLUMN category TEXT DEFAULT 'Other'"
        )

    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS dashboard_budgets (
            username TEXT NOT NULL,
            category TEXT NOT NULL,
            budget_limit TEXT NOT NULL,
            PRIMARY KEY (username, category)
        )
    """)
    db_connection.commit()

    # Dashboard tabs
    tabview = ctk.CTkTabview(dashboard)
    tabview.pack(fill="both", expand=True, padx=15, pady=10)

    home_tab = tabview.add("Home")

    create_goals_tab(tabview, username, db_connection)

    refresh_bills = create_bills_tab(
        tabview, username, db_connection,
        lambda: refresh_dashboard()
    )

    refresh_paycheck_calendar = create_paycheck_calendar_tab(
        tabview, username, db_connection
    )

    refresh_reports = create_reports_tab(
        tabview, username, db_connection
    )

    content = ScrollableFrame(home_tab, fg_color=background)
    content.pack(fill="both", expand=True)

    default_categories = [
        "Food", "Transportation", "Entertainment",
        "Housing", "Utilities", "Shopping"
    ]

    # Reusable functions
    def label(parent, text, size=14, color=text_color, bold=False):
        font = ("Arial", size, "bold") if bold else ("Arial", size)
        return ctk.CTkLabel(parent, text=text, font=font, text_color=color)

    def frame(parent):
        return ctk.CTkFrame(parent, fg_color="transparent")

    def button(parent, text, command, width=120, delete=False):
        if delete:
            return ctk.CTkButton(
                parent, text=text, command=command, width=width,
                fg_color="#C62828", hover_color="#B71C1C"
            )
        return ctk.CTkButton(
            parent, text=text, command=command, width=width
        )

    def divider():
        ctk.CTkFrame(content, height=1, fg_color=border_color).pack(
            fill="x", padx=15, pady=18
        )

    def money(amount):
        return f"${amount:,.2f}"

    def valid_amount(value):
        try:
            amount = Decimal(value.strip())
            if not amount.is_finite() or amount <= 0:
                return None
            if amount != amount.quantize(Decimal("0.01")):
                return None
            return amount
        except (InvalidOperation, ValueError):
            return None

    def same_category(first, second):
        return (
            (first or "Other").strip().casefold()
            == (second or "Other").strip().casefold()
        )

    def current_month(transaction_date):
        try:
            saved_date = date.fromisoformat(transaction_date)
            today = date.today()
            return saved_date.year == today.year and saved_date.month == today.month
        except (ValueError, TypeError):
            return False

    def get_transactions():
        return db_connection.execute("""
            SELECT id, kind, transaction_date, description, amount, category
            FROM transactions WHERE username = ?
            ORDER BY transaction_date DESC, id DESC
        """, (username,)).fetchall()

    def get_budgets():
        return db_connection.execute("""
            SELECT category, budget_limit FROM dashboard_budgets
            WHERE username = ? ORDER BY category
        """, (username,)).fetchall()

    def get_categories():
        categories = default_categories.copy()
        names = [row[0] for row in get_budgets()]
        names += [row[5] for row in get_transactions() if row[1] == "Expense"]

        for name in names:
            if name and not any(same_category(name, c) for c in categories):
                if name.strip().casefold() not in ("income", "other"):
                    categories.append(name)

        return categories + ["Other"]

    def normalize_category(category):
        for existing in get_categories():
            if same_category(existing, category):
                return existing
        return category.strip()

    def popup_window(title, size):
        popup = ctk.CTkToplevel(dashboard)
        popup.title(title)
        popup.geometry(size)
        popup.configure(fg_color=background)
        popup.transient(dashboard)
        popup.grab_set()
        label(popup, title, 20, bold=True).pack(pady=15)
        return popup

    def entry_field(parent, title, value="", width=280):
        label(parent, title).pack()
        entry = ctk.CTkEntry(parent, width=width)
        entry.pack(pady=5)
        if value:
            entry.insert(0, str(value))
        return entry

    def category_field(parent, selected="Other"):
        category = ctk.CTkOptionMenu(
            parent, values=get_categories(), width=280
        )
        category.pack(pady=5)

        custom = ctk.CTkEntry(
            parent, placeholder_text="Enter custom category", width=280
        )

        def changed(choice):
            if choice == "Other":
                custom.pack(pady=5)
            else:
                custom.pack_forget()

        category.configure(command=changed)
        category.set(selected)
        changed(selected)
        return category, custom, changed

    def clear_frame(parent):
        for widget in parent.winfo_children():
            widget.destroy()

    # Dashboard heading
    label(content, "Budget Dashboard", 30, bold=True).pack(
        anchor="w", padx=15, pady=(10, 5)
    )

    month_label = label(content, date.today().strftime("%B %Y"), 16, gray)
    month_label.pack(anchor="w", padx=15, pady=(0, 15))

    # Summary boxes
    summary_frame = frame(content)
    summary_frame.pack(fill="x", padx=10)

    def create_card(column, title, color):
        summary_frame.grid_columnconfigure(column, weight=1, uniform="cards")

        card = ctk.CTkFrame(
            summary_frame, fg_color=card_color,
            border_color=border_color, border_width=1, corner_radius=12
        )
        card.grid(row=0, column=column, padx=5, sticky="nsew")

        label(card, title, 15, gray).pack(
            anchor="w", padx=18, pady=(18, 5)
        )

        amount = label(card, "$0.00", 30, color, True)
        amount.pack(anchor="w", padx=18, pady=(5, 18))
        return amount

    income_label = create_card(0, "Total Income", green)
    expense_label = create_card(1, "Total Expenses", red)
    remaining_label = create_card(2, "Remaining", text_color)

    divider()

    # Add or edit monthly budgets
    def set_budget(old_category=None, old_limit=None):
        popup = popup_window(
            "Edit Monthly Budget" if old_category else "Set Monthly Budget",
            "400x400"
        )

        label(popup, "Category").pack()
        category, custom, _ = category_field(popup, old_category or "Food")

        if old_category == "Other":
            custom.insert(0, "Other")

        limit_entry = entry_field(
            popup, "Monthly Spending Limit", old_limit or ""
        )

        error = label(popup, "", color=red)
        error.configure(wraplength=340)
        error.pack(pady=5)

        def save():
            name = category.get()

            if name == "Other":
                name = custom.get().strip()

            limit = valid_amount(limit_entry.get())

            if not name or limit is None:
                error.configure(text="Enter a category and valid positive amount.")
                return

            name = normalize_category(name)

            if same_category(name, "Income"):
                error.configure(text="Choose an expense category.")
                return

            for saved_name, _ in get_budgets():
                if same_category(saved_name, name) and saved_name != old_category:
                    error.configure(text="This budget already exists. Use Edit.")
                    return

            try:
                if old_category is not None:
                    db_connection.execute("""
                        UPDATE dashboard_budgets
                        SET category = ?, budget_limit = ?
                        WHERE username = ? AND category = ?
                    """, (name, str(limit), username, old_category))

                    # Update matching transactions and bills
                    if old_category != name:
                        for transaction in get_transactions():
                            if transaction[1] == "Expense" and same_category(
                                transaction[5], old_category
                            ):
                                db_connection.execute("""
                                    UPDATE transactions SET category = ?
                                    WHERE id = ? AND username = ?
                                """, (name, transaction[0], username))

                        db_connection.execute("""
                            UPDATE bills SET category = ?
                            WHERE username = ?
                            AND LOWER(TRIM(category)) = LOWER(TRIM(?))
                        """, (name, username, old_category))

                else:
                    db_connection.execute("""
                        INSERT INTO dashboard_budgets
                        (username, category, budget_limit) VALUES (?, ?, ?)
                    """, (username, name, str(limit)))

                db_connection.commit()

            except sqlite3.Error as e:
                db_connection.rollback()
                error.configure(text=str(e))
                return

            popup.destroy()
            refresh_dashboard()
            refresh_bills()

        button(popup, "Save Budget", save).pack(pady=15)

    def delete_budget(category):
        if not messagebox.askyesno(
            "Delete Budget",
            f"Remove the {category} budget?\nYour transactions will not be deleted.",
            parent=dashboard
        ):
            return

        try:
            db_connection.execute("""
                DELETE FROM dashboard_budgets
                WHERE username = ? AND category = ?
            """, (username, category))

            db_connection.commit()

        except sqlite3.Error as e:
            db_connection.rollback()
            messagebox.showerror("Database Error", str(e), parent=dashboard)
            return

        refresh_dashboard()

    # Monthly budget layout
    budget_header = frame(content)
    budget_header.pack(fill="x", padx=15)

    label(budget_header, "Monthly Budgets", 20, bold=True).pack(side="left")
    button(budget_header, "+ Set Budget", set_budget).pack(side="right")

    budget_frame = frame(content)
    budget_frame.pack(fill="x", padx=15, pady=10)

    def display_budgets(transactions):
        clear_frame(budget_frame)
        budgets = get_budgets()

        if not budgets:
            label(
                budget_frame, "No budgets yet. Click Set Budget to add one.",
                color=gray
            ).pack(anchor="w", pady=10)

        for category, limit in budgets:
            limit = Decimal(str(limit))

            if limit <= 0:
                continue

            spent = sum(
                (Decimal(str(t[4])) for t in transactions
                 if t[1] == "Expense"
                 and same_category(t[5], category)
                 and current_month(t[2])),
                Decimal("0.00")
            )

            remaining = limit - spent
            over = spent > limit

            row = frame(budget_frame)
            row.pack(fill="x", pady=(8, 3))

            label(row, category, 16, bold=True).pack(side="left")

            button(
                row, "Delete", lambda c=category: delete_budget(c), 60, True
            ).pack(side="right", padx=(5, 0))

            button(
                row, "Edit", lambda c=category, l=limit: set_budget(c, l), 55
            ).pack(side="right", padx=5)

            label(
                row, f"{money(spent)} / {money(limit)}",
                15, red if over else gray
            ).pack(side="right", padx=10)

            progress = ctk.CTkProgressBar(
                budget_frame, height=12, corner_radius=6,
                fg_color=("#D0D0D0", "#252527"),
                progress_color="#D32F2F" if over else "#49976C"
            )

            progress.pack(fill="x", pady=4)
            progress.set(max(0, min(float(spent / limit), 1)))

            if over:
                status = f"Over budget by {money(abs(remaining))}"
            elif remaining == 0:
                status = "Budget limit reached"
            else:
                status = f"{money(remaining)} left to spend"

            label(
                budget_frame, status, 13, red if remaining <= 0 else gray
            ).pack(anchor="w", pady=(0, 8))

    divider()

    # Add or edit transactions
    def transaction_form(transaction=None):
        popup = popup_window(
            "Edit Transaction" if transaction else "Add Transaction",
            "420x600"
        )

        label(popup, "Transaction Type").pack()

        kind = ctk.CTkOptionMenu(
            popup, values=["Income", "Expense"], width=280
        )
        kind.pack(pady=5)

        date_entry = entry_field(
            popup, "Date (YYYY-MM-DD)",
            transaction[2] if transaction else date.today().isoformat()
        )

        description = entry_field(
            popup, "Description", transaction[3] if transaction else ""
        )

        category_frame = frame(popup)
        category_frame.pack(pady=5)
        label(category_frame, "Expense Category").pack()

        selected = "Other"

        if transaction and transaction[1] == "Expense":
            selected = normalize_category(transaction[5] or "Other")

        category, custom, changed = category_field(category_frame, selected)

        def kind_changed(choice):
            if choice == "Income":
                category.configure(state="disabled")
                custom.pack_forget()
            else:
                category.configure(state="normal")
                changed(category.get())

        kind.configure(command=kind_changed)

        kind.set(
            "Income" if transaction and transaction[1] != "Expense"
            else "Expense"
        )

        kind_changed(kind.get())

        amount_entry = entry_field(
            popup, "Amount", transaction[4] if transaction else ""
        )

        error = label(popup, "", color=red)
        error.configure(wraplength=350)
        error.pack(pady=5)

        def save():
            amount = valid_amount(amount_entry.get())
            desc = description.get().strip()

            if not desc or amount is None:
                error.configure(text="Enter a description and positive amount.")
                return

            try:
                saved_date = date.fromisoformat(date_entry.get().strip()).isoformat()

            except ValueError:
                error.configure(text="Enter a date in YYYY-MM-DD format.")
                return

            if kind.get() == "Income":
                saved_kind = "Paycheck"
                name = "Income"

            else:
                saved_kind = "Expense"
                name = category.get()

                if name == "Other":
                    name = custom.get().strip() or "Other"

                name = normalize_category(name)

                if same_category(name, "Income"):
                    error.configure(text="Choose an expense category.")
                    return

            values = (saved_kind, saved_date, desc, str(amount), name)

            try:
                if transaction:
                    db_connection.execute("""
                        UPDATE transactions SET kind = ?, transaction_date = ?,
                        description = ?, amount = ?, category = ?
                        WHERE id = ? AND username = ?
                    """, values + (transaction[0], username))

                else:
                    db_connection.execute("""
                        INSERT INTO transactions
                        (kind, transaction_date, description, amount, category, username)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, values + (username,))

                db_connection.commit()

            except sqlite3.Error as e:
                db_connection.rollback()
                error.configure(text=str(e))
                return

            popup.destroy()
            refresh_dashboard()

        button(popup, "Save Transaction", save).pack(pady=15)

    def delete_transaction(transaction_id):
        if not messagebox.askyesno(
            "Delete Transaction", "Delete this transaction?", parent=dashboard
        ):
            return

        try:
            db_connection.execute("""
                DELETE FROM transactions WHERE id = ? AND username = ?
            """, (transaction_id, username))

            db_connection.commit()

        except sqlite3.Error as e:
            db_connection.rollback()
            messagebox.showerror("Database Error", str(e), parent=dashboard)
            return

        refresh_dashboard()

    # Recent transactions layout
    transaction_header = frame(content)
    transaction_header.pack(fill="x", padx=15, pady=5)

    label(
        transaction_header, "Recent Transactions", 20, bold=True
    ).pack(side="left")

    button(
        transaction_header, "+ Add Transaction", transaction_form
    ).pack(side="right")

    label(
        content,
        "Only expenses dated in the current month count toward monthly budgets.",
        12, gray
    ).pack(anchor="w", padx=15, pady=5)

    history_frame = frame(content)
    history_frame.pack(fill="x", padx=15, pady=10)

    def display_transactions(transactions):
        clear_frame(history_frame)

        headers = ["Date", "Description", "Category", "Amount", "Actions"]

        for column, title in enumerate(headers):
            history_frame.grid_columnconfigure(column, weight=1)

            label(history_frame, title, bold=True).grid(
                row=0, column=column, sticky="w", padx=3, pady=10
            )

        if not transactions:
            label(history_frame, "No transactions yet.", color=gray).grid(
                row=1, column=0, columnspan=5, sticky="w", pady=10
            )

        # Find transactions created by paid bills
        linked_transactions = db_connection.execute("""
            SELECT transaction_id FROM bills
            WHERE username = ? AND transaction_id IS NOT NULL
        """, (username,)).fetchall()

        linked_ids = [row[0] for row in linked_transactions]

        for index, transaction in enumerate(transactions):
            row = index * 2 + 2

            transaction_id, kind, saved_date, desc, amount, category = transaction

            expense = kind == "Expense"
            amount = ("-" if expense else "+") + money(Decimal(str(amount)))
            category = (category or "Other") if expense else "Income"

            ctk.CTkFrame(
                history_frame, height=1, fg_color=border_color
            ).grid(row=row - 1, column=0, columnspan=5, sticky="ew")

            values = [saved_date, desc or kind, category, amount]
            colors = [gray, text_color, text_color, red if expense else green]

            for column, value in enumerate(values):
                cell = label(history_frame, value, 14, colors[column])

                if column in (1, 2):
                    cell.configure(wraplength=150, justify="left")

                cell.grid(row=row, column=column, sticky="w", padx=3, pady=12)

            actions = frame(history_frame)
            actions.grid(row=row, column=4, sticky="w")

            # Bill payments are managed through the Bills tab
            if transaction_id in linked_ids:
                label(actions, "Manage in Bills", 12, gray).pack()
                continue

            button(
                actions, "Edit", lambda t=transaction: transaction_form(t), 50
            ).pack(side="left", padx=(0, 5))

            button(
                actions, "Delete", lambda t=transaction_id: delete_transaction(t),
                60, True
            ).pack(side="left")

    # Update all dashboard calculations
    def refresh_dashboard():
        transactions = get_transactions()
        income = Decimal("0.00")
        expenses = Decimal("0.00")

        month_label.configure(text=date.today().strftime("%B %Y"))

        for transaction in transactions:
            if current_month(transaction[2]):
                amount = Decimal(str(transaction[4]))

                if transaction[1] == "Expense":
                    expenses += amount
                else:
                    income += amount

        today = date.today()
        month_start = today.replace(day=1)
        next_month_start = (
            month_start + timedelta(days=32)
        ).replace(day=1)
        unpaid_bills = db_connection.execute("""
            SELECT amount FROM bills
            WHERE username = ? AND transaction_id IS NULL
            AND due_date >= ? AND due_date < ?
        """, (
            username,
            month_start.isoformat(),
            next_month_start.isoformat(),
        )).fetchall()
        expenses += sum(
            (Decimal(str(row[0])) for row in unpaid_bills),
            Decimal("0.00"),
        )

        income_label.configure(text=money(income))
        expense_label.configure(text=money(expenses))

        remaining_label.configure(
            text=money(income - expenses),
            text_color=red if expenses > income else text_color
        )

        display_budgets(transactions)
        display_transactions(transactions)
        refresh_paycheck_calendar()

        # Keep tabs updated when switching between them
    def refresh_tabs():
        refresh_dashboard()
        refresh_bills()

        if tabview.get() == "Reports":
            refresh_reports()

    tabview.configure(command=refresh_tabs)

    refresh_dashboard()
