
from flask import Blueprint, request, jsonify
from controllers.usuarioController import UsuarioController
from flask_jwt_extended import create_access_token
from controllers.recuperacionController import RecuperacionController

usuarioRuta = Blueprint('usuarioRuta', __name__)

@usuarioRuta.route('/api/usuarios', methods=['POST'])
def registrarUsuario():

    if request.content_type and 'multipart/form-data' in request.content_type:
        data = request.form.to_dict()
        fileFoto = request.files.get('fileFoto')
    else:
        data = request.get_json() or {}
        fileFoto = None

    resultado, status_code = UsuarioController.registrarUsuario(data, fileFoto)

    return jsonify(resultado), status_code

@usuarioRuta.route('/api/auth/login', methods=['POST'])
def login():

    data = request.get_json() or {}

    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({
            "error": "Se requiere username y password"
        }), 400

    resultado = UsuarioController.validarCredenciales(
        username,
        password
    )

    if isinstance(resultado, tuple):
        return jsonify(resultado[0]), resultado[1]

    usuario = resultado

    # Crear token de acceso
    tokenAcceso = create_access_token(
        identity=str(usuario.idUsuario)
    )

    return jsonify({
        "mensaje": "Inicio de sesión exitoso",
        "tokenAcceso": tokenAcceso,
        "usuario": usuario.toDict()
    }), 200


@usuarioRuta.route('/api/auth/recuperar', methods=['POST'])
def solicitarRecuperacion():

    data = request.get_json() or {}

    correo = data.get('correo')

    if not correo:
        return jsonify({
            "error": "Se requiere el correo electrónico"
        }), 400

    resultado, status_code = RecuperacionController.solicitarRecuperacion(
        correo
    )

    return jsonify(resultado), status_code



@usuarioRuta.route('/api/auth/verificar-codigo', methods=['POST'])
def verificarCodigo():

    data = request.get_json() or {}

    correo = data.get('correo')
    codigo = data.get('codigo')

    if not correo or not codigo:
        return jsonify({
            "error": "Se requiere correo y código"
        }), 400

    resultado, status_code = RecuperacionController.verificarCodigo(
        correo,
        codigo
    )

    return jsonify(resultado), status_code


@usuarioRuta.route('/api/auth/cambiar-password', methods=['POST'])
def cambiarPassword():

    data = request.get_json() or {}

    correo = data.get('correo')
    codigo = data.get('codigo')
    passwordNueva = data.get('passwordNueva')

    if not correo or not codigo or not passwordNueva:
        return jsonify({
            "error": "Se requiere correo, código y nueva contraseña"
        }), 400

    resultado, status_code = RecuperacionController.cambiarPassword(
        correo,
        codigo,
        passwordNueva
    )

    return jsonify(resultado), status_code
