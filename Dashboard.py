import customtkinter as ctk
from datetime import date
from decimal import Decimal, InvalidOperation

from Goals import create_goals_tab
from Bills import create_bills_tab
from Savings import create_savings_tab
from Reports import create_reports_tab


def show_dashboard(parent):
   

    dashboard = ctk.CTkToplevel(parent)
    dashboard.title("Dashboard")
    dashboard.geometry("650x650")

    tabview = ctk.CTkTabview(dashboard)
    tabview.pack(fill="both", expand=True, padx=15, pady=15)
    home_tab = tabview.add("Home")
    goals_tab = create_goals_tab(tabview)
    bills_tab = create_bills_tab(tabview)
    savings_tab = create_savings_tab(tabview)
    reports_tab = create_reports_tab(tabview)

    transactions = []
    selected_transaction = None

    def read_fields():
        date_text = date_entry.get().strip()
        try:
            transaction_date = date.fromisoformat(date_text)
            if transaction_date.isoformat() != date_text:
                raise ValueError
        except ValueError:
            status_label.configure(text="Enter a valid date in YYYY-MM-DD format.", text_color="red")
            return None

        try:
            amount = Decimal(amount_entry.get().strip())
            if not amount.is_finite() or amount <= 0:
                raise ValueError
            rounded_amount = amount.quantize(Decimal("0.01"))
            if amount != rounded_amount:
                raise ValueError
        except (InvalidOperation, ValueError):
            status_label.configure(text="Enter a positive amount like 25.50.", text_color="red")
            return None

        description = description_entry.get().strip()
        return transaction_date, description, rounded_amount

    def render_history():
        for child in history_frame.winfo_children():
            child.destroy()

        for index, (kind, (transaction_date, description, amount)) in enumerate(transactions):
            if kind == "Expense":
                sign = "-"
            else:
                sign = "+"

            label = description or kind
            ctk.CTkButton(
                history_frame,
                text=f"{transaction_date}   {label}   {sign}${amount:,.2f}",
                anchor="w",
                height=32,
                fg_color=("gray85", "gray25") if index == selected_transaction else "transparent",
                command=lambda selected_index=index: load_selected_transaction(selected_index),
            ).pack(fill="x", pady=2)

    def refresh_dashboard():
        nonlocal selected_transaction
        income = Decimal("0.00")
        spending = Decimal("0.00")
        selected_transaction = None

        for kind, (_, _, amount) in transactions:
            if kind == "Expense":
                spending += amount
            else:
                income += amount

        render_history()

        income_label.configure(text=f"Income: ${income:,.2f}")
        spending_label.configure(text=f"Spending: ${spending:,.2f}")
        remaining_label.configure(text=f"Remaining: ${income - spending:,.2f}")

    def reset_fields():
        date_entry.delete(0, ctk.END)
        date_entry.insert(0, date.today().isoformat())
        description_entry.delete(0, ctk.END)
        amount_entry.delete(0, ctk.END)

    def add_transaction(kind):
        fields = read_fields()
        if fields is None:
            return

        transactions.insert(0, (kind, fields))
        refresh_dashboard()
        reset_fields()
        status_label.configure(text=f"{kind} added.", text_color="green")

    def load_selected_transaction(index):
        nonlocal selected_transaction
        selected_transaction = index
        kind, (transaction_date, description, amount) = transactions[index]
        render_history()
        date_entry.delete(0, ctk.END)
        date_entry.insert(0, transaction_date.isoformat())
        description_entry.delete(0, ctk.END)
        description_entry.insert(0, description)
        amount_entry.delete(0, ctk.END)
        amount_entry.insert(0, f"{amount:.2f}")
        status_label.configure(
            text=f"{kind} selected. Edit the fields and click Save Changes.",
            text_color=("gray10", "gray90"),
        )

    def save_changes():
        if selected_transaction is None:
            status_label.configure(text="Select a transaction to edit.", text_color="red")
            return

        fields = read_fields()
        if fields is None:
            return

        index = selected_transaction
        kind, _ = transactions[index]
        transactions[index] = (kind, fields)
        refresh_dashboard()
        reset_fields()
        status_label.configure(text="Changes saved for this session.", text_color="green")

    def delete_selected():
        if selected_transaction is None:
            status_label.configure(text="Select a transaction to delete.", text_color="red")
            return

        del transactions[selected_transaction]
        refresh_dashboard()
        reset_fields()
        status_label.configure(text="Transaction deleted.", text_color="green")

    ctk.CTkLabel(home_tab, text="Budget Dashboard", font=("Arial", 20)).pack(pady=15)

    income_label = ctk.CTkLabel(home_tab, text="Income: $0.00")
    income_label.pack()
    spending_label = ctk.CTkLabel(home_tab, text="Spending: $0.00")
    spending_label.pack()
    remaining_label = ctk.CTkLabel(home_tab, text="Remaining: $0.00")
    remaining_label.pack()

    ctk.CTkLabel(home_tab, text="Date (YYYY-MM-DD)").pack(pady=(15, 0))
    date_entry = ctk.CTkEntry(home_tab)
    date_entry.pack(pady=4)

    ctk.CTkLabel(home_tab, text="Description (optional)").pack()
    description_entry = ctk.CTkEntry(home_tab, width=35)
    description_entry.pack(pady=4)

    ctk.CTkLabel(home_tab, text="Amount").pack()
    amount_entry = ctk.CTkEntry(home_tab)
    amount_entry.pack(pady=4)

    add_buttons = ctk.CTkFrame(home_tab)
    add_buttons.pack(pady=5)
    ctk.CTkButton(
        add_buttons, text="Add Paycheck", command=lambda: add_transaction("Paycheck")
    ).pack(side=ctk.LEFT)
    ctk.CTkButton(
        add_buttons, text="Add Expense", command=lambda: add_transaction("Expense")
    ).pack(side=ctk.LEFT)

    status_label = ctk.CTkLabel(home_tab, text="")
    status_label.pack(pady=5)

    ctk.CTkLabel(home_tab, text="Transaction History").pack(pady=(10, 5))
    history_frame = ctk.CTkScrollableFrame(home_tab, height=150, width=500)
    history_frame.pack(fill="x", padx=20)

    edit_buttons = ctk.CTkFrame(home_tab)
    edit_buttons.pack(pady=5)
    ctk.CTkButton(edit_buttons, text="Save Changes", command=save_changes).pack(side=ctk.LEFT)
    ctk.CTkButton(edit_buttons, text="Delete Selected", command=delete_selected).pack(side=ctk.LEFT)

    ctk.CTkButton(dashboard, text="Close Dashboard", command=dashboard.destroy).pack(pady=10)

    reset_fields()
