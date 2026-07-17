#imports
from flask import Flask, render_template, request, redirect 
from database.database import iniciar_banco, cadastrar_candidato, listar_candidatos

app = Flask(__name__)

@app.route('/')
def home():
  return render_template('index.html')

@app.route('/cadastrar', methods=['POST'])
def cadastrar():
   nome = request.form.get('nome')
   email = request.form.get('email')
   telefone = request.form.get('telefone')
   resumo =  request.form.get('resumo')

   cadastrar_candidato(nome,email,telefone,resumo)

   return redirect('/')

@app.route('/candidatos', methods=['GET'])
def candidatos():
  listar_pessoas = listar_candidatos()
  return render_template('candidatos.html', candidatos=listar_pessoas)





if __name__ == '__main__':
    app.run(debug=True)

 