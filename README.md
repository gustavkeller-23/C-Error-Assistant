# C Error Assistant

Este projeto é um assistente de detecção de erros em código C que utiliza a análise de um compilador (GCC) juntamente com um modelo de Machine Learning para fornecer feedbacks aprimorados, identificando padrões de erro e apontando a linha problemática.

Ele é composto por três partes principais: uma **API** (FastAPI), um **Front-end** (React) e um **Pipeline de Treinamento** (Machine Learning).

---

## 🚀 Como rodar a API

A API é feita em Python (FastAPI). Para rodá-la, siga os passos abaixo a partir da raiz do projeto:

1. Acesse o diretório da API:
   ```bash
   cd API
   ```
2. Recomendado: Crie um ambiente virtual e ative-o:
   ```bash
   python -m venv venv
   # No Windows:
   venv\Scripts\activate
   # No Linux/Mac:
   source venv/bin/activate
   ```
3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
4. Inicie o servidor da API:
   ```bash
   uvicorn main:app --reload
   ```
   *A API ficará disponível em `http://localhost:8000`.*

---

## 💻 Como rodar o Front-end

O Front-end foi construído em React. Para inicializá-lo:

1. Acesse o diretório do Front-end a partir da raiz:
   ```bash
   cd front-end
   ```
2. Instale as dependências usando NPM:
   ```bash
   npm install
   ```
3. Inicie a aplicação de desenvolvimento:
   ```bash
   npm start
   ```
   *A interface abrirá automaticamente no navegador em `http://localhost:3000`.*

---

## 🧠 Como treinar o modelo de Machine Learning

O pipeline de ML encontra-se na pasta `C_ML_Trainer`. Ele realiza a etapa de carregamento de dados, construção de features (TF-IDF), validação cruzada e treinamento final do SVM multi-label.

1. Acesse o diretório de treinamento a partir da raiz:
   ```bash
   cd C_ML_Trainer
   ```
2. (Se for necessário) Instale as dependências de Machine Learning:
   ```bash
   pip install -r requirements.txt
   ```
3. Execute o script principal de treinamento:
   ```bash
   python train.py
   ```
4. O script exibirá o processo de avaliação (cross-validation, f1-macro) e, ao final, o modelo consolidado (`classifier.joblib`) será exportado automaticamente na pasta `C_ML_Trainer/models/`.

---

## 🔄 O que fazer quando o modelo for atualizado?

Caso você tenha treinado um modelo novo através do `train.py`, o novo arquivo foi salvo no caminho `C_ML_Trainer/models/classifier.joblib`. 

**Não é necessário copiar ou mover o arquivo de modelo gerado!**
A API já está programada (no arquivo `API/modelo.py`) para ler o modelo `.joblib` diretamente desse diretório de treinamento. 

Portanto, para aplicar o modelo atualizado em produção ou testes locais:
- Se a API estiver desligada, apenas inicie-a e o novo modelo será carregado.
- Se a API estiver rodando no momento em que você finalizou o treinamento, você **precisa reiniciar a API** (parar o processo do `uvicorn` com `Ctrl+C` e iniciá-lo novamente). Como o modelo é muito pesado, ele é carregado para a memória apenas uma vez na inicialização da API.