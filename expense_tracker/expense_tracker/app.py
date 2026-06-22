from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import json
import os
import requests
from collections import defaultdict

app = Flask(__name__)
app.config['SECRET_KEY'] = 'family-expense-tracker-secret-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///expenses.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# =====================
# Models
# =====================

class FamilyMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), default='Member')  # Admin, Member
    avatar_color = db.Column(db.String(20), default='#6366f1')
    expenses = db.relationship('Expense', backref='member', lazy=True)
    budgets = db.relationship('Budget', backref='member', lazy=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    icon = db.Column(db.String(10), default='💰')
    color = db.Column(db.String(20), default='#6366f1')
    expenses = db.relationship('Expense', backref='category', lazy=True)
    budgets = db.relationship('Budget', backref='category', lazy=True)

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    note = db.Column(db.Text, default='')
    member_id = db.Column(db.Integer, db.ForeignKey('family_member.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Float, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, nullable=False)
    member_id = db.Column(db.Integer, db.ForeignKey('family_member.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=True)

# =====================
# Routes
# =====================

@app.route('/')
def index():
    members = FamilyMember.query.all()
    if not members:
        return redirect(url_for('setup'))
    return redirect(url_for('dashboard'))

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    if request.method == 'POST':
        names = request.form.getlist('member_name[]')
        roles = request.form.getlist('member_role[]')
        colors = ['#6366f1','#f43f5e','#10b981','#f59e0b','#3b82f6','#8b5cf6','#ec4899','#14b8a6']
        for i, name in enumerate(names):
            if name.strip():
                member = FamilyMember(
                    name=name.strip(),
                    role=roles[i] if i < len(roles) else 'Member',
                    avatar_color=colors[i % len(colors)]
                )
                db.session.add(member)

        # Default categories
        default_cats = [
            ('Food & Dining', '🍽️', '#f59e0b'),
            ('Transport', '🚗', '#3b82f6'),
            ('Shopping', '🛍️', '#ec4899'),
            ('Health', '🏥', '#10b981'),
            ('Education', '📚', '#6366f1'),
            ('Entertainment', '🎬', '#8b5cf6'),
            ('Bills & Utilities', '⚡', '#f43f5e'),
            ('Groceries', '🛒', '#14b8a6'),
            ('Other', '💰', '#6b7280'),
        ]
        for name, icon, color in default_cats:
            cat = Category(name=name, icon=icon, color=color)
            db.session.add(cat)

        db.session.commit()
        flash('Family setup complete!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('setup.html')

@app.route('/dashboard')
def dashboard():
    members = FamilyMember.query.all()
    categories = Category.query.all()
    now = datetime.utcnow()

    # Current month expenses
    month_expenses = Expense.query.filter(
        db.extract('month', Expense.date) == now.month,
        db.extract('year', Expense.date) == now.year
    ).all()

    total_spent = sum(e.amount for e in month_expenses)

    # By member
    member_totals = {}
    for m in members:
        member_totals[m.id] = sum(e.amount for e in month_expenses if e.member_id == m.id)

    # By category
    cat_totals = {}
    for c in categories:
        total = sum(e.amount for e in month_expenses if e.category_id == c.id)
        if total > 0:
            cat_totals[c.id] = {'name': c.name, 'icon': c.icon, 'color': c.color, 'total': total}

    # Recent expenses
    recent = Expense.query.order_by(Expense.date.desc()).limit(10).all()

    # Daily trend (last 7 days)
    daily = []
    for i in range(6, -1, -1):
        day = now - timedelta(days=i)
        total = sum(e.amount for e in month_expenses
                   if e.date.date() == day.date())
        daily.append({'date': day.strftime('%a'), 'total': total})

    return render_template('dashboard.html',
        members=members,
        categories=categories,
        total_spent=total_spent,
        member_totals=member_totals,
        cat_totals=cat_totals,
        recent=recent,
        daily=daily,
        now=now
    )

@app.route('/expenses')
def expenses():
    members = FamilyMember.query.all()
    categories = Category.query.all()

    member_id = request.args.get('member_id', type=int)
    category_id = request.args.get('category_id', type=int)
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int, default=datetime.utcnow().year)

    query = Expense.query
    if member_id:
        query = query.filter_by(member_id=member_id)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if month:
        query = query.filter(db.extract('month', Expense.date) == month)
        query = query.filter(db.extract('year', Expense.date) == year)

    all_expenses = query.order_by(Expense.date.desc()).all()
    total = sum(e.amount for e in all_expenses)

    return render_template('expenses.html',
        expenses=all_expenses,
        members=members,
        categories=categories,
        total=total,
        filters={'member_id': member_id, 'category_id': category_id, 'month': month, 'year': year}
    )

@app.route('/add_expense', methods=['POST'])
def add_expense():
    data = request.get_json()
    expense = Expense(
        title=data['title'],
        amount=float(data['amount']),
        date=datetime.strptime(data['date'], '%Y-%m-%d'),
        note=data.get('note', ''),
        member_id=int(data['member_id']),
        category_id=int(data['category_id'])
    )
    db.session.add(expense)
    db.session.commit()
    return jsonify({'success': True, 'id': expense.id})

@app.route('/delete_expense/<int:expense_id>', methods=['DELETE'])
def delete_expense(expense_id):
    expense = Expense.query.get_or_404(expense_id)
    db.session.delete(expense)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/budget')
def budget():
    members = FamilyMember.query.all()
    categories = Category.query.all()
    now = datetime.utcnow()

    budgets = Budget.query.filter_by(month=now.month, year=now.year).all()
    month_expenses = Expense.query.filter(
        db.extract('month', Expense.date) == now.month,
        db.extract('year', Expense.date) == now.year
    ).all()

    budget_data = []
    for cat in categories:
        budget = next((b for b in budgets if b.category_id == cat.id and b.member_id is None), None)
        spent = sum(e.amount for e in month_expenses if e.category_id == cat.id)
        budget_data.append({
            'category': cat,
            'budget_amount': budget.amount if budget else 0,
            'spent': spent,
            'budget_id': budget.id if budget else None,
            'percent': min(100, (spent / budget.amount * 100)) if budget and budget.amount > 0 else 0
        })

    return render_template('budget.html', budget_data=budget_data, members=members, categories=categories, now=now)

@app.route('/set_budget', methods=['POST'])
def set_budget():
    data = request.get_json()
    now = datetime.utcnow()
    existing = Budget.query.filter_by(
        category_id=data['category_id'],
        member_id=data.get('member_id'),
        month=now.month,
        year=now.year
    ).first()
    if existing:
        existing.amount = float(data['amount'])
    else:
        budget = Budget(
            amount=float(data['amount']),
            month=now.month,
            year=now.year,
            category_id=data['category_id'],
            member_id=data.get('member_id')
        )
        db.session.add(budget)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/members')
def members():
    all_members = FamilyMember.query.all()
    now = datetime.utcnow()
    member_data = []
    for m in all_members:
        month_total = sum(
            e.amount for e in m.expenses
            if e.date.month == now.month and e.date.year == now.year
        )
        all_time = sum(e.amount for e in m.expenses)
        top_cat = {}
        for e in m.expenses:
            top_cat[e.category.name] = top_cat.get(e.category.name, 0) + e.amount
        top = max(top_cat, key=top_cat.get) if top_cat else 'None'
        member_data.append({
            'member': m,
            'month_total': month_total,
            'all_time': all_time,
            'top_category': top,
            'expense_count': len(m.expenses)
        })
    return render_template('members.html', member_data=member_data)

@app.route('/add_member', methods=['POST'])
def add_member():
    data = request.get_json()
    colors = ['#6366f1','#f43f5e','#10b981','#f59e0b','#3b82f6','#8b5cf6','#ec4899','#14b8a6']
    count = FamilyMember.query.count()
    member = FamilyMember(
        name=data['name'],
        role=data.get('role', 'Member'),
        avatar_color=colors[count % len(colors)]
    )
    db.session.add(member)
    db.session.commit()
    return jsonify({'success': True, 'id': member.id})

@app.route('/delete_member/<int:member_id>', methods=['DELETE'])
def delete_member(member_id):
    member = FamilyMember.query.get_or_404(member_id)
    db.session.delete(member)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/stats')
def api_stats():
    now = datetime.utcnow()
    members = FamilyMember.query.all()
    categories = Category.query.all()

    # Last 6 months
    monthly = []
    for i in range(5, -1, -1):
        d = now - timedelta(days=i*30)
        total = db.session.query(db.func.sum(Expense.amount)).filter(
            db.extract('month', Expense.date) == d.month,
            db.extract('year', Expense.date) == d.year
        ).scalar() or 0
        monthly.append({'month': d.strftime('%b'), 'total': round(total, 2)})

    return jsonify({'monthly': monthly})

@app.route('/ai_suggestions', methods=['POST'])
def ai_suggestions():
    data = request.get_json()
    api_key = data.get('api_key', '')

    now = datetime.utcnow()
    members = FamilyMember.query.all()
    categories = Category.query.all()

    month_expenses = Expense.query.filter(
        db.extract('month', Expense.date) == now.month,
        db.extract('year', Expense.date) == now.year
    ).all()

    # Build summary
    total = sum(e.amount for e in month_expenses)
    cat_breakdown = defaultdict(float)
    member_breakdown = defaultdict(float)
    for e in month_expenses:
        cat_breakdown[e.category.name] += e.amount
        member_breakdown[e.member.name] += e.amount

    cat_str = "\n".join([f"- {k}: ₹{v:.0f}" for k, v in sorted(cat_breakdown.items(), key=lambda x: -x[1])])
    mem_str = "\n".join([f"- {k}: ₹{v:.0f}" for k, v in sorted(member_breakdown.items(), key=lambda x: -x[1])])

    prompt = f"""You are a smart family financial advisor. Analyze this family's expense data for {now.strftime('%B %Y')} and give practical, specific suggestions.

EXPENSE SUMMARY:
Total Spent: ₹{total:.0f}
Family Members: {', '.join([m.name for m in members])}

By Category:
{cat_str}

By Member:
{mem_str}

Provide 5 specific, actionable suggestions to help this family save money and manage expenses better. 
Format each suggestion with:
- A clear title
- Specific advice based on their actual spending
- Estimated savings potential

Be friendly, specific, and practical. Use Indian Rupee (₹) context."""

    if not api_key:
        # Demo suggestions without API key
        suggestions = generate_demo_suggestions(cat_breakdown, total)
        return jsonify({'suggestions': suggestions, 'demo': True})

    try:
        response = requests.post(
            'https://api.anthropic.com/v1/messages',
            headers={
                'x-api-key': api_key,
                'anthropic-version': '2023-06-01',
                'content-type': 'application/json'
            },
            json={
                'model': 'claude-sonnet-4-20250514',
                'max_tokens': 1500,
                'messages': [{'role': 'user', 'content': prompt}]
            },
            timeout=30
        )
        result = response.json()
        text = result['content'][0]['text']
        return jsonify({'suggestions': text, 'demo': False})
    except Exception as e:
        suggestions = generate_demo_suggestions(cat_breakdown, total)
        return jsonify({'suggestions': suggestions, 'demo': True, 'error': str(e)})

def generate_demo_suggestions(cat_breakdown, total):
    suggestions = []
    sorted_cats = sorted(cat_breakdown.items(), key=lambda x: -x[1])

    if sorted_cats:
        top_cat, top_amount = sorted_cats[0]
        suggestions.append(f"💡 **Reduce {top_cat} Spending**\nYour highest expense is {top_cat} at ₹{top_amount:.0f}. Try setting a weekly limit and tracking every purchase in this category. Potential savings: ₹{top_amount*0.2:.0f}/month.")

    if total > 0:
        suggestions.append(f"📊 **50/30/20 Budget Rule**\nYour total spending is ₹{total:.0f}. Apply the 50/30/20 rule: 50% needs, 30% wants, 20% savings. Target monthly savings: ₹{total*0.2:.0f}.")

    suggestions.append("🛒 **Meal Planning**\nPlan weekly meals to reduce food and grocery expenses. Batch cooking on weekends can save 25-30% on food costs.")
    suggestions.append("⚡ **Review Subscriptions**\nAudit all recurring subscriptions and bills. Cancel unused services. Many families save ₹500-2000/month this way.")
    suggestions.append("🎯 **Set Category Budgets**\nUse the Budget section to set limits for each category. Getting alerts when you approach limits helps avoid overspending.")

    return "\n\n".join(suggestions)

@app.route('/api/data')
def api_data():
    members = FamilyMember.query.all()
    categories = Category.query.all()
    return jsonify({
        'members': [{'id': m.id, 'name': m.name, 'color': m.avatar_color} for m in members],
        'categories': [{'id': c.id, 'name': c.name, 'icon': c.icon, 'color': c.color} for c in categories]
    })

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5050)
