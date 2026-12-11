
import os
import secrets
import yagmail

from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

from database import db
from models.personaModel import Persona
from models.recuperacionModel import Recuperacion
from werkzeug.security import check_password_hash


class RecuperacionController:

    @staticmethod
    def solicitarRecuperacion(correo):

        persona = Persona.query.filter_by(correo=correo).first()

        if not persona or not persona.usuarios:
            return {
                "mensaje": "Si el correo está registrado, recibirás un código de recuperación."
            }, 200

        usuario = persona.usuarios

        # Generar código de 6 dígitos
        codigo = str(secrets.randbelow(900000) + 100000)

        # Encriptar el código
        codigoEncriptado = generate_password_hash(codigo)

        # Fecha de expiración: 10 minutos
        fechaExpiracion = datetime.utcnow() + timedelta(minutes=10)

        try:
            # Invalidar códigos anteriores
            Recuperacion.query.filter_by(
                idUsuario=usuario.idUsuario,
                usado=False
            ).update({"usado": True})

            # Crear nuevo registro
            nuevaRecuperacion = Recuperacion(
                idUsuario=usuario.idUsuario,
                codigo=codigoEncriptado,
                fechaExpiracion=fechaExpiracion,
                usado=False
            )

            db.session.add(nuevaRecuperacion)
            db.session.commit()

            # Configuración del correo
            userCorreo = os.getenv('USER_EMAIL')
            passwordCorreo = os.getenv('PASSWORD_EMAIL')

            if not userCorreo or not passwordCorreo:
                raise ValueError("Credenciales de correo no configuradas")

            email = yagmail.SMTP(
                user=userCorreo,
                password=passwordCorreo
            )

            mensaje = f"""
            Hola,

            Hemos recibido una solicitud para recuperar tu contraseña.

            Tu código de verificación es: {codigo}

            Este código vence en 10 minutos.

            Si no solicitaste este cambio, ignora este mensaje.
            """

            email.send(
                to=correo,
                subject="Recuperación de contraseña",
                contents=mensaje
            )

            return {
                "mensaje": "Si el correo está registrado, recibirás un código de recuperación."
            }, 200

        except Exception as e:
            db.session.rollback()
            print(f"Error en recuperación: {str(e)}")

            return {
                "error": "No fue posible enviar el código de recuperación"
            }, 500


    @staticmethod
    def verificarCodigo(correo, codigo):

        persona = Persona.query.filter_by(correo=correo).first()

        if not persona or not persona.usuarios:
            return {"error": "Código incorrecto o vencido"}, 400

        usuario = persona.usuarios

        recuperacion = Recuperacion.query.filter_by(
            idUsuario=usuario.idUsuario,
            usado=False
        ).order_by(
            Recuperacion.idRecuperacion.desc()
        ).first()

        if not recuperacion:
            return {"error": "No existe una solicitud de recuperación"}, 400

        # Comprobar si el código venció
        if datetime.utcnow() > recuperacion.fechaExpiracion:
            recuperacion.usado = True
            db.session.commit()

            return {"error": "El código ha vencido"}, 400

        # Comparar el código recibido con el código encriptado
        if not check_password_hash(recuperacion.codigo, codigo):
            return {"error": "El código es incorrecto"}, 400

        return {
            "mensaje": "Código verificado correctamente"
        }, 200


    @staticmethod
    def cambiarPassword(correo, codigo, passwordNueva):

        persona = Persona.query.filter_by(correo=correo).first()

        if not persona or not persona.usuarios:
            return {"error": "Solicitud de recuperación inválida"}, 400

        usuario = persona.usuarios

        recuperacion = Recuperacion.query.filter_by(
            idUsuario=usuario.idUsuario,
            usado=False
        ).order_by(
            Recuperacion.idRecuperacion.desc()
        ).first()

        if not recuperacion:
            return {"error": "No existe una solicitud de recuperación"}, 400

        if datetime.utcnow() > recuperacion.fechaExpiracion:
            recuperacion.usado = True
            db.session.commit()
            return {"error": "El código ha vencido"}, 400

        if not check_password_hash(recuperacion.codigo, codigo):
            return {"error": "El código es incorrecto"}, 400

        if len(passwordNueva) < 8:
            return {"error": "La contraseña debe tener mínimo 8 caracteres"}, 400

        try:
            # Encriptar y actualizar la contraseña
            usuario.setPassword(passwordNueva)

            # Marcar el código como utilizado
            recuperacion.usado = True

            db.session.commit()

            return {
                "mensaje": "Contraseña actualizada correctamente"
            }, 200

        except Exception as e:
            db.session.rollback()

            return {
                "error": f"Error al actualizar la contraseña: {str(e)}"
            }, 500

