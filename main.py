"""Family Monthly Expenses Tracker

This program helps track family monthly expenses with early and actual payment dates.
Allows users to input multiple expenses and generates a structured table with PDF export.
"""

from datetime import datetime, timedelta
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
import os
import re
import calendar


def validate_expense_name(name):
    """Validate that expense name contains no digits."""
    return not any(char.isdigit() for char in name)


def normalize_brand_and_services(name):
    """Normalize brand and service names to their standard forms."""
    name_lower = name.lower().strip()
    
    # Financial Institutions & Payment Providers
    financial_mappings = [
        (r'\b(bofa|bo\s+fa|bank\s+of\s+america)\b', 'BoFA'),
        (r'\baffirm\b', 'Affirm'),
        (r'\b(afterpay|after\s+pay)\b', 'Afterpay'),
        (r'\bklarna\b', 'Klarna'),
        (r'\bdiscover\b', 'Discover'),
        (r'\b(credit\s+one|creditone)\b', 'Credit One'),
        (r'\b(capital\s+one|capitalone)\b', 'Capital One'),
        (r'\bmilestone\b', 'Milestone'),
    ]
    
    # Utilities, Subscriptions, and Digital Services
    service_mappings = [
        (r'\bfpl\b', 'FPL'),
        (r'\bapple\b', 'Apple'),
        (r'\bicloud\b', 'iCloud'),
        (r'\b(at&t|att|at\s+t)\b', 'AT&T'),
        (r'\b(chatgpt|chat\s+gpt)\b', 'ChatGPT'),
        (r'\b(youtube|you\s+tube)\b', 'YouTube'),
        (r'\b(faceapp|face\s+app)\b', 'FaceApp'),
    ]
    
    # Fixed Expense Names
    fixed_mappings = [
        (r'\bschool\b', 'School'),
        (r'\b(apt\s+insurance|apartment\s+insurance)\b', 'Apt insurance'),
        (r'\b(car\s+insurance)\b', 'Car insurance'),
        (r'\b(rent\s+one)\b', 'Rent one'),
        (r'\b(rent\s+two)\b', 'Rent two'),
        (r'\b(rent\s+three)\b', 'Rent three'),
        (r'\b(rent\s+four)\b', 'Rent four'),
        (r'\b(subs\s+for\s+robert|subscriptions\s+for\s+robert)\b', 'Subs for Robert'),
        (r'\b(car\s+wash)\b', 'Car wash'),
        (r'\blawyer\b', 'Lawyer'),
    ]
    
    result = name_lower
    
    # Apply all mappings in order
    for pattern, replacement in financial_mappings + service_mappings + fixed_mappings:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    
    return result


def capitalize_personal_names(name):
    """Capitalize personal names within the expense name."""
    personal_names = ["Vadim", "Robert", "Veronika", "Jessi"]
    
    result = name
    for person_name in personal_names:
        # Case-insensitive replacement
        result = re.sub(r'\b' + person_name + r'\b', person_name, result, flags=re.IGNORECASE)
    
    return result


def determine_payment_method(expense_name):
    """Determine payment method based on normalized expense name."""
    name_lower = expense_name.lower()
    
    # Debit card expenses (keywords from normalized names)
    debit_keywords = [
        "rent",
        "affirm",
        "afterpay",
        "bofa",
        "discover",
        "credit one",
        "capital one",
        "milestone",
        "klarna",
        "lawyer"
    ]
    
    # Credit card expenses (keywords from normalized names)
    credit_keywords = [
        "school",
        "apt insurance",
        "car insurance",
        "fpl",
        "apple",
        "icloud",
        "at&t",
        "faceapp",
        "chatgpt",
        "youtube",
        "subs for robert",
        "car wash"
    ]
    
    # Check debit keywords
    for keyword in debit_keywords:
        if keyword in name_lower:
            return "Debit"
    
    # Check credit keywords
    for keyword in credit_keywords:
        if keyword in name_lower:
            return "Credit"
    
    # Default payment method
    return "Other"


def check_duplicate_expense(new_expense, expenses_list):
    """Check if an expense already exists in the list.
    
    A duplicate is detected when name (normalized), payment date, and amount all match.
    
    Args:
        new_expense: dict with keys 'name', 'actual_payment_date', 'amount'
        expenses_list: list of existing expense dictionaries
    
    Returns:
        True if a matching expense exists, False otherwise
    """
    new_name_lower = new_expense['name'].lower()
    new_date = new_expense['actual_payment_date'].date()
    new_amount = new_expense['amount']
    
    for exp in expenses_list:
        exp_name_lower = exp['name'].lower()
        exp_date = exp['actual_payment_date'].date()
        exp_amount = exp['amount']
        
        # Check if all three fields match (case-insensitive for name)
        if (exp_name_lower == new_name_lower and 
            exp_date == new_date and 
            abs(exp_amount - new_amount) < 0.0001):  # account for float precision
            return True
    
    return False


def parse_and_execute_delete_command(raw_input, expenses):
    """Parse a delete command of the form:
    1111 delete <expense name> <MM/DD/YYYY> <amount>
    If a matching expense exists it will be removed from the expenses list.
    Returns True if a delete command was detected (and executed or not), False otherwise.
    """
    if not raw_input:
        return False
    parts = raw_input.strip().split()
    if len(parts) < 4:
        return False

    # Support two formats:
    # 1111 <name> <MM/DD/YYYY> <amount>
    # delete <name> <MM/DD/YYYY> <amount>
    if parts[0] == '1111':
        if len(parts) < 4:
            return False
        # name is parts[1:-2]
        date_token = parts[-2]
        amount_token = parts[-1]
        name_tokens = parts[1:-2]
    elif parts[0].lower() == 'delete':
        if len(parts) < 4:
            return False
        date_token = parts[-2]
        amount_token = parts[-1]
        name_tokens = parts[1:-2]
    else:
        return False
    if not name_tokens:
        print("Delete command malformed: missing expense name.")
        return True
    name_input = ' '.join(name_tokens)

    # Normalize name input for matching
    norm_name = normalize_brand_and_services(name_input)
    norm_name = capitalize_personal_names(norm_name)
    norm_name = norm_name[0].upper() + norm_name[1:] if norm_name else norm_name
    norm_name_lower = norm_name.lower()

    # Parse date
    try:
        del_date = datetime.strptime(date_token, "%m/%d/%Y")
    except Exception:
        print(f"Delete command malformed: invalid date '{date_token}'. Use MM/DD/YYYY.")
        return True

    # Parse amount
    try:
        del_amount = float(amount_token)
    except Exception:
        print(f"Delete command malformed: invalid amount '{amount_token}'.")
        return True

    # Find matching expense
    found_index = None
    for i, exp in enumerate(expenses):
        exp_name_norm = normalize_brand_and_services(exp['name'])
        exp_name_norm = capitalize_personal_names(exp_name_norm)
        exp_name_norm = exp_name_norm[0].upper() + exp_name_norm[1:] if exp_name_norm else exp_name_norm
        if exp_name_norm.lower() == norm_name_lower and exp['actual_payment_date'].date() == del_date.date() and abs(exp['amount'] - del_amount) < 0.0001:
            found_index = i
            break

    if found_index is None:
        print("No matching expense found to delete.")
        return True

    # Ask for confirmation before deleting; require explicit yes/no
    candidate = expenses[found_index]
    prompt = f"Confirm deletion of '{candidate['name']}' {candidate['actual_payment_date'].strftime('%m/%d/%Y')} ${candidate['amount']:.2f}? (yes/no): "
    while True:
        resp = input(prompt).strip().lower()
        if resp in ['yes', 'y']:
            removed = expenses.pop(found_index)
            print(f"Deleted expense: {removed['name']} {removed['actual_payment_date'].strftime('%m/%d/%Y')} ${removed['amount']:.2f}")
            break
        elif resp in ['no', 'n']:
            print("Deletion cancelled.")
            break
        else:
            print("Please enter 'yes' or 'no'.")
    return True

def get_expense(expenses, year, month, credit_cards):
    """Get expense details from user with support for back-navigation and special commands.

    Fields order: name -> day -> amount
    Entering '0000' or 'delete' at any prompt moves one step back and clears that previous field.
    The delete-row command (1111 ... or delete ...) is supported at any prompt and will ask for confirmation.
    
    Args:
        expenses: list of existing expenses (for delete command)
        year: selected year for expense dates
        month: selected month (1-12) for expense dates
    """
    print("\n" + "="*50)
    print("Enter expense details:")
    print("="*50)

    # Get max days in selected month/year for validation
    max_day = calendar.monthrange(year, month)[1]

    name = None
    payment_date = None
    amount = None

    fields = ['name', 'day', 'amount']
    idx = 0

    while idx < len(fields):
        field = fields[idx]

        if field == 'name':
            raw = input("Expense name (what is it for / source): ").strip()
            # Check delete-row command
            if parse_and_execute_delete_command(raw, expenses):
                # after deletion, stay at same field
                continue
            # Field-level back-step
            if raw.lower() in ['0000', 'delete']:
                if idx == 0:
                    # clear current and re-enter name
                    print("Field cleared. Please re-enter the expense name.")
                    continue
                else:
                    # go back one field
                    prev = idx - 1
                    if fields[prev] == 'name':
                        name = None
                    elif fields[prev] == 'day':
                        payment_date = None
                    elif fields[prev] == 'amount':
                        amount = None
                    idx = prev
                    continue

            if not raw:
                print("Please enter a valid expense name.")
                continue
            if not validate_expense_name(raw):
                print("Error: Expense name cannot contain numbers. Please try again.")
                continue
            # Normalize in order
            name = normalize_brand_and_services(raw)
            name = capitalize_personal_names(name)
            name = name[0].upper() + name[1:] if name else name
            idx += 1

        elif field == 'day':
            raw = input(f"Payment day of month (1-{max_day}): ").strip()
            if parse_and_execute_delete_command(raw, expenses):
                continue
            if raw.lower() in ['0000', 'delete']:
                # go back to previous field (name)
                prev = idx - 1
                if fields[prev] == 'name':
                    name = None
                idx = prev
                continue
            try:
                day = int(raw)
                if day < 1 or day > max_day:
                    print(f"Please enter a valid day between 1 and {max_day}.")
                    continue
                payment_date = datetime(year, month, day)
                idx += 1
            except ValueError:
                print("Please enter a valid number.")
                continue

        elif field == 'amount':
            raw = input("Amount in USD: $").strip()
            if parse_and_execute_delete_command(raw, expenses):
                continue
            if raw.lower() in ['0000', 'delete']:
                # go back to previous field (day)
                prev = idx - 1
                if fields[prev] == 'day':
                    payment_date = None
                idx = prev
                continue
            try:
                amt = float(raw)
                if amt < 0:
                    print("Amount must be positive.")
                    continue
                amount = amt
                idx += 1
            except ValueError:
                print("Please enter a valid number.")
                continue

    # All fields entered, compute early date
    early_payment_date = payment_date - timedelta(days=4)

    # Attempt to determine payment method automatically
    payment_method = determine_payment_method(name)
    # If unable to classify, ask the user explicitly until a valid choice is given
    if payment_method == "Other":
        while True:
            resp = input("How will this expense be paid? (Debit / Credit): ").strip().lower()
            if resp in ['debit', 'd']:
                payment_method = 'Debit'
                break
            elif resp in ['credit', 'c']:
                payment_method = 'Credit'
                break
            else:
                print("Please enter 'Debit' or 'Credit'.")

    # If payment method is Credit, ask which credit card was used
    credit_card_name = ""
    credit_card_owner = ""
    if payment_method == 'Credit':
        # If no configured cards, offer to add one now
        if not credit_cards:
            while True:
                add_now = input("No credit cards configured. Add one now? (yes/no): ").strip().lower()
                if add_now in ['yes', 'y']:
                    # collect minimal card info
                    cname = input("Credit card name: ").strip()
                    owner = input("Card owner (optional): ").strip()
                    while True:
                        try:
                            limit = float(input("Credit limit (USD): ").strip())
                            break
                        except ValueError:
                            print("Please enter a numeric value for credit limit.")
                    while True:
                        try:
                            avail = float(input("Starting available credit (USD): ").strip())
                            break
                        except ValueError:
                            print("Please enter a numeric value for available credit.")
                    credit_cards.append({
                        'name': cname.title(),
                        'owner': owner.title() if owner else '',
                        'limit': limit,
                        'available': avail
                    })
                    break
                elif add_now in ['no', 'n']:
                    print("Proceeding without configured cards; you'll enter a card name for this expense.")
                    break
                else:
                    print("Please enter 'yes' or 'no'.")

        # If cards exist, display list and ask user to select by number
        if credit_cards:
            print("\nSelect credit card for this expense:")
            for idx, card in enumerate(credit_cards, start=1):
                print(f"  {idx}. {card['name']} (Owner: {card.get('owner','')}, Limit: ${card.get('limit',0):.2f}, Available: ${card.get('available',0):.2f})")
            while True:
                sel = input("Enter card number: ").strip()
                try:
                    si = int(sel)
                    if 1 <= si <= len(credit_cards):
                        credit_card_name = credit_cards[si-1]['name']
                        credit_card_owner = credit_cards[si-1].get('owner','')
                        break
                except ValueError:
                    pass
                print(f"Please enter a number between 1 and {len(credit_cards)}.")
        else:
            # fallback: ask for freeform card name and owner
            cc = input("Which credit card was used for this expense? (enter card name): ").strip()
            co = input("Card owner (optional): ").strip()
            credit_card_name = cc.title() if cc else ''
            credit_card_owner = co.title() if co else ''

    expense_dict = {
        "name": name,
        "early_payment_date": early_payment_date,
        "actual_payment_date": payment_date,
        "amount": amount,
        "payment_method": payment_method,
        "credit_card_name": credit_card_name,
        "credit_card_owner": credit_card_owner
    }
    
    # Check for duplicate expenses
    if check_duplicate_expense(expense_dict, expenses):
        print(f"\n⚠️  WARNING: This expense already exists:")
        print(f"     Name: {name}")
        print(f"     Date: {payment_date.strftime('%m/%d/%Y')}")
        print(f"     Amount: ${amount:.2f}")
        
        while True:
            response = input("\nAdd anyway? (yes/no): ").strip().lower()
            if response in ['yes', 'y']:
                print("Duplicate expense added.")
                return expense_dict
            elif response in ['no', 'n']:
                print("Expense not added.")
                return None  # Signal that expense was cancelled
            else:
                print("Please enter 'yes' or 'no'.")
    
    return expense_dict


def add_more_expenses():
    """Ask if user wants to add another expense."""
    while True:
        response = input("\nAdd another expense? (yes/no): ").strip().lower()
        if response in ['yes', 'y']:
            return True
        elif response in ['no', 'n']:
            return False
        else:
            print("Please enter 'yes' or 'no'.")


def export_to_pdf(expenses, year=None, month=None, filename=None, profile=None, credit_cards=None):
    """Export expenses table to PDF file.
    
    Args:
        expenses: list of expense dictionaries
        year: year for the title (defaults to current year if None)
        month: month for the title (defaults to current month if None)
        filename: output filename (optional)
    """
    # Set defaults
    if year is None:
        year = datetime.now().year
    if month is None:
        month = datetime.now().month
    
    if filename is None:
        month_name = calendar.month_name[month]
        safe_profile = profile.replace(' ', '_') if profile else 'Profile'
        month_name = calendar.month_name[month]
        filename = f"{safe_profile}_Family_Monthly_Expenses_{month_name}_{year}.pdf"
    
    # Create the PDF
    doc = SimpleDocTemplate(filename, pagesize=letter)
    elements = []
    
    # Add title
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#1f4788'),
        spaceAfter=12,
        alignment=1  # Center alignment
    )
    month_name = calendar.month_name[month]
    display_profile = f"{profile} - " if profile else ''
    title = Paragraph(f"{display_profile}Family Monthly Expenses - {month_name} {year}", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.3*inch))
    
    # Sort expenses by actual payment date
    sorted_expenses = sorted(expenses, key=lambda x: x["actual_payment_date"])
    
    # Create table data
    table_data = [
        ["Expense Name", "Early Payment", "Actual Payment", "Amount (USD)", "Payment Method"]
    ]
    
    total = 0
    for expense in sorted_expenses:
        early_date = expense["early_payment_date"].strftime("%m/%d/%Y")
        actual_date = expense["actual_payment_date"].strftime("%m/%d/%Y")
        amount = expense["amount"]
        payment_method = expense["payment_method"]
        
        table_data.append([
            expense["name"],
            early_date,
            actual_date,
            f"${amount:.2f}",
            payment_method
        ])
        total += amount
    
    # Add total row
    table_data.append(["TOTAL", "", "", f"${total:.2f}", ""])
    
    # Create table with styling
    table = Table(table_data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e6f0ff')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f0f0f0')]),
        ('ALIGN', (3, 0), (3, -1), 'RIGHT'),
        ('RIGHTPADDING', (3, 0), (3, -1), 15),
    ]))
    
    elements.append(table)
    
    # Add credit funding summary to PDF if any
    plan = compute_credit_funding_plan(expenses, credit_cards or [])
    if plan:
        elements.append(Spacer(1, 0.3*inch))
        subtitle_style = ParagraphStyle(
            'SubTitle',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=8,
            alignment=0
        )
        elements.append(Paragraph("Credit Card Funding Summary", subtitle_style))
        funding_table_data = [["Card Name", "Limit", "Start Avail", "Charges", "Funding Req", "End Avail"]]
        total_fund = total_charges = 0
        for (card, owner), data in plan.items():
            display_name = f"{card}"
            funding_table_data.append([
                display_name,
                owner,
                f"${data['limit']:.2f}",
                f"${data['starting_available']:.2f}",
                f"${data['total_charges']:.2f}",
                f"${data['funding_required']:.2f}",
                f"${data['ending_available']:.2f}"])
            total_fund += data['funding_required']
            total_charges += data['total_charges']
        funding_table_data.append(["TOTAL", "", "", "", f"${total_charges:.2f}", f"${total_fund:.2f}", ""]) 
        ftable = Table(funding_table_data, colWidths=[2*inch, 1.5*inch, 1*inch, 1*inch, 1*inch, 1*inch, 1*inch])
        ftable.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f0f0f0')]),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ]))
        elements.append(ftable)

    # Build PDF
    doc.build(elements)
    return filename


def display_table(expenses):
    """Display expenses in a structured table sorted chronologically."""
    if not expenses:
        print("No expenses to display.")
        return
    
    # Sort expenses by actual payment date
    sorted_expenses = sorted(expenses, key=lambda x: x["actual_payment_date"])
    
    print("\n" + "="*120)
    print("FAMILY MONTHLY EXPENSES")
    print("="*120)
    
    # Print header
    print(f"{'Expense Name':<20} {'Early Payment':<18} {'Actual Payment':<18} {'Amount (USD)':<15} {'Payment Method':<15}")
    print("-"*120)
    
    # Print rows
    total = 0
    for expense in sorted_expenses:
        early_date = expense["early_payment_date"].strftime("%m/%d/%Y")
        actual_date = expense["actual_payment_date"].strftime("%m/%d/%Y")
        amount = expense["amount"]
        payment_method = expense["payment_method"]
        
        print(f"{expense['name']:<20} {early_date:<18} {actual_date:<18} ${amount:>13.2f}  {payment_method:<15}")
        total += amount
    
    # Print footer with total
    print("-"*120)
    print(f"{'TOTAL':<20} {'':<18} {'':<18} ${total:>13.2f}  {'':<15}")
    print("="*120)


def compute_credit_funding_plan(expenses, credit_cards):
    """Compute credit funding plan per card.

    Returns a dict mapping card name -> {
        'limit': float,
        'starting_available': float,
        'total_charges': float,
        'funding_required': float,
        'ending_available': float
    }
    """
    # Build initial map from configured cards
    card_map = {}
    for card in credit_cards:
        name = card.get('name')
        owner = card.get('owner', '')
        key = (name, owner)
        card_map[key] = {
            'limit': float(card.get('limit', 0)),
            'starting_available': float(card.get('available', 0)),
            'available': float(card.get('available', 0)),
            'total_charges': 0.0,
            'funding_required': 0.0
        }

    # Also allow expenses referencing unknown cards
    # Process expenses in chronological order
    sorted_exp = sorted(expenses, key=lambda x: x['actual_payment_date'])
    for exp in sorted_exp:
        if exp.get('payment_method') != 'Credit':
            continue
        card_name = exp.get('credit_card_name') or exp.get('credit_card') or 'Unknown Card'
        card_owner = exp.get('credit_card_owner') or ''
        key = (card_name, card_owner)
        amt = float(exp.get('amount', 0))
        if key not in card_map:
            # initialize unknown card with zero limits
            card_map[key] = {
                'limit': 0.0,
                'starting_available': 0.0,
                'available': 0.0,
                'total_charges': 0.0,
                'funding_required': 0.0
            }

        entry = card_map[key]
        entry['total_charges'] += amt
        if amt <= entry['available']:
            entry['available'] -= amt
        else:
            top_up = amt - entry['available']
            entry['funding_required'] += top_up
            entry['available'] = 0.0

    # Finalize ending_available
    result = {}
    for (name, owner), data in card_map.items():
        key = (name, owner)
        result[key] = {
            'limit': data['limit'],
            'starting_available': data['starting_available'],
            'total_charges': data['total_charges'],
            'funding_required': data['funding_required'],
            'ending_available': data['available']
        }
    return result


def display_funding_summary(expenses, credit_cards=None):
    """Display credit funding plan including limits and starting availability.

    Accepts `credit_cards` (list) to use configured starting available values; otherwise blanks.
    """
    plan = compute_credit_funding_plan(expenses, credit_cards or [])
    if not plan:
        print("\nNo credit card funding obligations detected.")
        return

    print("\n" + "="*120)
    print("CREDIT CARD FUNDING PLAN")
    print("="*120)
    print(f"{'Card Name':<25} {'Owner':<15} {'Limit':>10} {'Start Avail':>15} {'Charges':>12} {'Funding Req':>14} {'End Avail':>12}")
    print('-'*120)
    total_charges = total_funding = 0
    for (card, owner), data in plan.items():
        print(f"{card:<25} {owner:<15} ${data['limit']:>9.2f} ${data['starting_available']:>14.2f} ${data['total_charges']:>11.2f} ${data['funding_required']:>13.2f} ${data['ending_available']:>11.2f}")
        total_charges += data['total_charges']
        total_funding += data['funding_required']
    print('-'*120)
    print(f"{'TOTAL':<25} {'':<15} {'':>10} {'':>15} ${total_charges:>11.2f} ${total_funding:>13.2f} {'':>12}")


def main():
    """Main program loop."""
    print("\n" + "="*50)
    print("FAMILY MONTHLY EXPENSES TRACKER")
    print("="*50)
    
    # Prompt for profile/owner, year and month
    profile = input("\nEnter profile / owner name (e.g., Veronika, Vadim, Family): ").strip()
    if not profile:
        profile = 'Profile'

    # Prompt for year and month
    while True:
        try:
            year = int(input("\nEnter the year (e.g., 2026): "))
            if year < 1900 or year > 2100:
                print("Please enter a year between 1900 and 2100.")
                continue
            break
        except ValueError:
            print("Please enter a valid year.")
    
    while True:
        try:
            month = int(input("Enter the month (1-12): "))
            if month < 1 or month > 12:
                print("Please enter a month between 1 and 12.")
                continue
            break
        except ValueError:
            print("Please enter a valid month.")
    
    month_name = calendar.month_name[month]
    print(f"\nTrack your family's monthly expenses for {month_name} {year}.")
    print(f"Profile: {profile}")
    print("(Early payment date is 4 days before the actual payment date)")
    # Help message for special commands
    print("\nSpecial input commands:")
    print(" - Field reset: enter '0000' or 'delete' at any prompt to clear the current field and re-enter it.")
    print(" - Delete a row: enter '1111' or 'delete' <expense name> <MM/DD/YYYY> <amount>' at any prompt to remove a matching expense.")
    print("   Example: 1111 Affirm Veronika 02/24/2026 100")
    print("   Example: delete Affirm Veronika 02/24/2026 100")
    print(" - All matching is keyword-based and case-insensitive. Deletions require confirmation.")
    
    # Credit card configuration
    credit_cards = []
    while True:
        resp = input("\nDo you want to add credit cards now? (yes/no): ").strip().lower()
        if resp in ['yes', 'y']:
            # Add cards loop
            while True:
                cname = input("Credit card name: ").strip()
                owner = input("Card owner (optional): ").strip()
                while True:
                    try:
                        limit = float(input("Credit limit (USD): ").strip())
                        break
                    except ValueError:
                        print("Please enter a numeric value for credit limit.")
                while True:
                    try:
                        avail = float(input("Starting available credit (USD): ").strip())
                        break
                    except ValueError:
                        print("Please enter a numeric value for available credit.")
                credit_cards.append({
                    'name': cname.title(),
                    'owner': owner.title() if owner else '',
                    'limit': limit,
                    'available': avail
                })
                more = input("Add another credit card? (yes/no): ").strip().lower()
                if more not in ['yes', 'y']:
                    break
            break
        elif resp in ['no', 'n']:
            break
        else:
            print("Please enter 'yes' or 'no'.")

    # Show card summary if any
    if credit_cards:
        print("\nCredit cards configured:")
        print(f"{'Card Name':<25} {'Owner':<15} {'Limit':>10} {'Available':>12}")
        print('-'*65)
        for c in credit_cards:
            print(f"{c['name']:<25} {c.get('owner',''):<15} ${c['limit']:>9.2f} ${c['available']:>11.2f}")

    expenses = []
    
    # Get first expense
    expense = get_expense(expenses, year, month, credit_cards)
    if expense is not None:
        expenses.append(expense)
    
    # Get additional expenses
    while add_more_expenses():
        expense = get_expense(expenses, year, month, credit_cards)
        if expense is not None:
            expenses.append(expense)
    
    # Display results
    display_table(expenses)
    # Display credit card funding summary
    display_funding_summary(expenses, credit_cards)
    
    # Ask about PDF export
    while True:
        export_choice = input("\nWould you like to export this table to a PDF? (yes/no): ").strip().lower()
        if export_choice in ['yes', 'y']:
            try:
                pdf_filename = export_to_pdf(expenses, year, month, profile=profile, credit_cards=credit_cards)
                print(f"\n✓ PDF successfully exported to: {pdf_filename}")
            except Exception as e:
                print(f"\n✗ Error exporting to PDF: {e}")
            break
        elif export_choice in ['no', 'n']:
            print("\nNo PDF exported.")
            break
        else:
            print("Please enter 'yes' or 'no'.")


if __name__ == "__main__":
    main()
