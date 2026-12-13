from collections.abc import Callable
from decimal import Decimal
import sqlite3

import customtkinter as ctk


def create_savings_tab(
    tabview: ctk.CTkTabview,
    username: str,
    db_connection: sqlite3.Connection,
) -> Callable[[], None]:
    tab = tabview.add("Savings")
    background = ("#EBEBEB", "#242424")
    card_color = ("#FFFFFF", "#343434")
    border_color = ("#B5B5B5", "#555555")
    gray = ("#666666", "#B8B5BF")
    green = ("#228B22", "#00C853")

    content = ctk.CTkFrame(tab, fg_color=background)
    content.pack(fill="both", expand=True, padx=10, pady=10)

    ctk.CTkLabel(content, text="Savings", font=("Arial", 30, "bold")).pack(
        anchor="w", padx=15, pady=(10, 15)
    )

    card = ctk.CTkFrame(
        content,
        fg_color=card_color,
        border_color=border_color,
        border_width=1,
        corner_radius=12,
    )
    card.pack(fill="x", padx=5)

    ctk.CTkLabel(
        card, text="Total Gross Income", font=("Arial", 15), text_color=gray
    ).pack(anchor="w", padx=18, pady=(18, 5))

    total_label = ctk.CTkLabel(
        card, text="$0.00", font=("Arial", 30, "bold"), text_color=green
    )
    total_label.pack(anchor="w", padx=18, pady=(5, 18))

    def refresh_total() -> None:
        paycheck_amounts = db_connection.execute(
            "SELECT amount FROM transactions "
            "WHERE username = ? AND kind = 'Paycheck'",
            (username,),
        ).fetchall()
        total = sum(
            (Decimal(str(row[0])) for row in paycheck_amounts),
            Decimal("0.00"),
        )
        total_label.configure(text=f"${total:,.2f}")

    refresh_total()
    return refresh_total
