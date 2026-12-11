
from database import db
from datetime import datetime

class Recuperacion(db.Model):
    __tablename__ = 'recuperaciones'

    idRecuperacion = db.Column(db.Integer, primary_key=True, autoincrement=True)
    idUsuario = db.Column(db.Integer, db.ForeignKey('usuarios.idUsuario'), nullable=False)
    codigo = db.Column(db.String(200), nullable=False)
    fechaExpiracion = db.Column(db.DateTime, nullable=False)
    usado = db.Column(db.Boolean, default=False)
    
    usuario = db.relationship('Usuario', backref='recuperaciones')
