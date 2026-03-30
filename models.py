from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

shared_docs = db.Table(
    'shared_docs',
    db.Column('document_id', db.Integer, db.ForeignKey('document.id'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    documents = db.relationship('Document', back_populates='owner', cascade='all, delete-orphan')
    shared_documents = db.relationship('Document', secondary=shared_docs, back_populates='shared_with')

    def __repr__(self):
        return f"<User {self.username}>"

class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    owner = db.relationship('User', back_populates='documents')
    shared_with = db.relationship('User', secondary=shared_docs, back_populates='shared_documents')

    def __repr__(self):
        return f"<Document {self.title} owner={self.owner.username}>"