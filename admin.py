
import os
from flask import session, redirect, url_for, request
from flask_admin import Admin, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from db import get_db_connection

class MyModelView(ModelView):
    def is_accessible(self):
        return session.get('user_id') is not None

    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for('login', next=request.url))

class UserView(MyModelView):
    column_list = ('id', 'email', 'username', 'balance', 'created_at')
    form_columns = ('email', 'username', 'balance')

class TransactionView(MyModelView):
    column_list = ('id', 'user_id', 'symbol', 'shares', 'price', 'trade_type', 'created_at')
    form_columns = ('user_id', 'symbol', 'shares', 'price', 'trade_type')

class PriceView(MyModelView):
    column_list = ('id', 'symbol', 'ts', 'open', 'high', 'low', 'close', 'volume')
    form_columns = ('symbol', 'ts', 'open', 'high', 'low', 'close', 'volume')

def setup_admin(app):
    admin = Admin(app, name='StockSim Admin', template_mode='bootstrap3')
    
    # Since we are not using SQLAlchemy, we can't use ModelView directly.
    # We need to create our own base class and implement the necessary methods.
    # However, for the sake of simplicity, I will use a different approach.
    # I will create a custom view for each model and manually handle the CRUD operations.
    
    class UserAdminView(BaseView):
        @expose('/')
        def index(self):
            conn = get_db_connection()
            users = conn.execute('SELECT * FROM users').fetchall()
            conn.close()
            return self.render('admin/user_list.html', users=users)

    class TransactionAdminView(BaseView):
        @expose('/')
        def index(self):
            conn = get_db_connection()
            transactions = conn.execute('SELECT * FROM transactions').fetchall()
            conn.close()
            return self.render('admin/transaction_list.html', transactions=transactions)

    class PriceAdminView(BaseView):
        @expose('/')
        def index(self):
            conn = get_db_connection()
            prices = conn.execute('SELECT * FROM prices').fetchall()
            conn.close()
            return self.render('admin/price_list.html', prices=prices)

    admin.add_view(UserAdminView(name='Users', endpoint='users'))
    admin.add_view(TransactionAdminView(name='Transactions', endpoint='transactions'))
    admin.add_view(PriceAdminView(name='Prices', endpoint='prices'))
