from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, firestore
import base64
from werkzeug.security import generate_password_hash, check_password_hash

# Configuração: Aponta corretamente para a pasta templates um nível acima
app = Flask(__name__, template_folder='../templates')
CORS(app)

# 1. CONFIGURAÇÃO FIREBASE
try:
    cred = credentials.Certificate("firebase_credentials.json")
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("🔥 Conexão ao Firebase estabelecida com sucesso!")
except Exception as e:
    print(f"❌ ERRO CRÍTICO AO INICIAR FIREBASE: {e}")


# --- ROTAS PARA SERVIR AS PÁGINAS HTML (CORREÇÃO DOS BOTÕES) ---

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login.html')
def pagina_login():
    return render_template('login.html')

@app.route('/registo.html')
def pagina_registo():
    return render_template('registo.html')

@app.route('/perfil_produtor.html')
def pagina_perfil():
    return render_template('perfil_produtor.html')


# --- ROTAS DA API ---

@app.route('/api/produtores/registar', methods=['POST'])
def registar():
    try:
        dados = request.get_json()
        if not dados or 'password' not in dados:
            return jsonify({"erro": "Dados ou password em falta"}), 400
            
        password_hashed = generate_password_hash(dados.get('password'))
        
        db.collection('produtores').add({
            "nome": dados.get('nome'),
            "email": dados.get('email'),
            "password": password_hashed,
            "lat": dados.get('lat'),
            "lng": dados.get('lng'),
            "morada_texto": dados.get('morada_texto'),
            "whatsapp": "",
            "produtos_detalhados": [],
            "foto": ""
        })
        return jsonify({"status": "sucesso"}), 201
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/api/produtores/login', methods=['POST'])
def login():
    try:
        dados = request.get_json()
        email = dados.get('email')
        password_fornecida = dados.get('password')
        
        query = db.collection('produtores').where('email', '==', email).limit(1).stream()
        
        for doc in query:
            p = doc.to_dict()
            if check_password_hash(p.get('password'), password_fornecida):
                return jsonify({"status": "sucesso", "id": doc.id, "nome": p.get('nome')}), 200
        
        return jsonify({"status": "erro", "mensagem": "Credenciais inválidas"}), 401
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/api/produtores/meus_dados/<id>', methods=['GET'])
def meus_dados(id):
    try:
        doc = db.collection('produtores').document(id).get()
        if doc.exists:
            p = doc.to_dict()
            p.pop('password', None)
            return jsonify(p), 200
        return jsonify({"erro": "Não encontrado"}), 404
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/api/produtores/atualizar_perfil', methods=['POST'])
def atualizar():
    try:
        dados = request.get_json()
        pid = dados.get('id')
        db.collection('produtores').document(pid).update({
            "nome": dados.get('nome'),
            "whatsapp": dados.get('whatsapp'),
            "produtos_detalhados": dados.get('produtos_detalhados')
        })
        return jsonify({"status": "sucesso"}), 200
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/api/produtores/upload_foto', methods=['POST'])
def upload_foto():
    try:
        file = request.files['foto']
        pid = request.form.get('id')
        base64_string = base64.b64encode(file.read()).decode('utf-8')
        url_foto = f"data:{file.content_type};base64,{base64_string}"
        db.collection('produtores').document(pid).update({"foto": url_foto})
        return jsonify({"status": "sucesso", "url": url_foto}), 200
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

@app.route('/api/produtores/localizacao', methods=['GET'])
def obter_localizacoes():
    try:
        lista = []
        for doc in db.collection('produtores').stream():
            p = doc.to_dict()
            p.pop('password', None)
            if 'lat' in p and 'lng' in p:
                p['id'] = doc.id
                p['lat'] = float(p['lat'])
                p['lng'] = float(p['lng'])
                lista.append(p)
        return jsonify(lista), 200
    except Exception as e:
        return jsonify({"erro": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)