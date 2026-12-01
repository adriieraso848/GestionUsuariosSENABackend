
import os
import random
import string
import yagmail

from werkzeug.utils import secure_filename
from database import db
from models.personaModel import Persona
from models.usuarioModel import Usuario


class UsuarioController:

    @staticmethod
    def generarPasswordTemporal(longitud=8):
        caracteres = string.ascii_letters + string.digits + "!@#$*"
        return "".join(random.choice(caracteres) for _ in range(longitud))

    @staticmethod
    def enviarCredencialesAlCorreo(destinatario, username, password):
        try:
            userCorreo = os.getenv('USER_EMAIL')
            passwordCorreo = os.getenv('PASSWORD__EMAIL')

            if not userCorreo or not passwordCorreo:
                print("Advertencia: Credenciales de correo no configuradas en .env")
                return False

            email = yagmail.SMTP(
                user=userCorreo,
                password=passwordCorreo
            )

            asunto = "Credenciales de Acceso - Sistema"

            mensaje = f"""
            Hola,

            Se ha registrado exitosamente en el sistema.

            Usuario: {username}
            Contraseña temporal: {password}

            Por favor, ingrese a la plataforma y cambie su contraseña.
            """

            email.send(
                to=destinatario,
                subject=asunto,
                contents=mensaje
            )

            return True

        except Exception as e:
            print(f"Error al enviar correo: {str(e)}")
            return False

    @staticmethod
    def registrarUsuario(data, fileFoto=None):

        identificacion = data.get('identificacion')
        nombres = data.get('nombres')
        apellidos = data.get('apellidos')
        correo = data.get('correo')
        username = data.get('username')
        tipo = data.get('tipo')

        # Validar campos obligatorios
        if not all([identificacion, nombres, apellidos, correo, username, tipo]):
            return {"error": "Faltan campos obligatorios para el registro"}, 400

        # Validar identificación duplicada
        if Persona.query.filter_by(identificacion=identificacion).first():
            return {"error": "La identificación ya se encuentra registrada"}, 400

        # Validar correo duplicado
        if Persona.query.filter_by(correo=correo).first():
            return {"error": "El correo electrónico ya se encuentra registrado"}, 400

        # Validar username duplicado
        if Usuario.query.filter_by(username=username).first():
            return {"error": "El nombre de usuario ya existe"}, 400

        # Procesar fotografía opcional
        rutaFoto = None

        if fileFoto:
            carpetaUpload = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                'static',
                'fotos'
            )

            os.makedirs(carpetaUpload, exist_ok=True)

            filename = secure_filename(
                f"{identificacion}_{fileFoto.filename}"
            )

            rutaArchivo = os.path.join(carpetaUpload, filename)
            fileFoto.save(rutaArchivo)

            hostname = os.getenv('HOSTNAME', '127.0.0.1')
            app_port = os.getenv('APP_PORT', '5000')

            rutaFoto = f"http://{hostname}:{app_port}/static/fotos/{filename}"

        try:
            # Crear persona
            nuevaPersona = Persona(
                identificacion=identificacion,
                nombres=nombres,
                apellidos=apellidos,
                correo=correo,
                foto=rutaFoto
            )

            db.session.add(nuevaPersona)
            db.session.flush()

            # Generar contraseña temporal
            passwordTemporal = UsuarioController.generarPasswordTemporal()

            # Crear usuario
            nuevoUsuario = Usuario(
                idPersona=nuevaPersona.idPersona,
                username=username,
                tipo=tipo,
                estado='Activo'
            )

            # Encriptar contraseña
            nuevoUsuario.setPassword(passwordTemporal)

            db.session.add(nuevoUsuario)

            # Guardar en PostgreSQL
            db.session.commit()

            # Enviar credenciales
            correoEnviado = UsuarioController.enviarCredencialesAlCorreo(
                correo,
                username,
                passwordTemporal
            )

            mensaje = "Usuario registrado correctamente."

            if correoEnviado:
                mensaje += " Las credenciales fueron enviadas al correo."
            else:
                mensaje += " No se pudo enviar el correo."

            return {
                "mensaje": mensaje,
                "usuario": nuevoUsuario.toDict()
            }, 201

        except Exception as e:
            db.session.rollback()

            return {
                "error": f"Error interno al registrar usuario: {str(e)}"
            }, 500

    @staticmethod
    def validarCredenciales(username, password):

        usuario = Usuario.query.filter_by(username=username).first()

        if not usuario or not usuario.checkPassword(password):
            return {"error": "Credenciales inválidas"}, 401

        if usuario.estado != 'Activo':
            return {"error": "El usuario se encuentra inactivo"}, 403

        return usuario