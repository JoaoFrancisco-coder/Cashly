from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from bson import ObjectId
import auth
import models
from database import users_collection, expenses_collection, categories_collection

app = FastAPI(title="Cashly API")

# Configuração de CORS (Essencial para o Frontend conseguir acessar a API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- AUTH ROUTES ---
@app.post("/auth/register")
def register(user: models.UserCreate):
    if users_collection.find_one({"email": user.email}):
        raise HTTPException(status_code=400, detail="Email já cadastrado")
    
    user_dict = user.dict()
    user_dict["password"] = auth.get_password_hash(user_dict["password"])
    users_collection.insert_one(user_dict)
    return {"message": "Usuário criado com sucesso!"}

@app.post("/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # O Swagger usa o campo 'username', então vamos pesquisar o email por ele
    db_user = users_collection.find_one({"email": form_data.username})
    
    if not db_user or not auth.verify_password(form_data.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Email ou senha incorretos")
    
    access_token = auth.create_access_token(data={"sub": db_user["email"]})
    return {"access_token": access_token, "token_type": "bearer"}

# --- USER ROUTES ---
@app.get("/users/me")
def read_users_me(current_user: dict = Depends(auth.get_current_user)):
    return current_user

# --- EXPENSES ROUTES ---
@app.post("/expenses")
def create_expense(expense: models.ExpenseCreate, current_user: dict = Depends(auth.get_current_user)):
    expense_dict = expense.dict()
    expense_dict["user_id"] = current_user["id"]
    
    # 1. Salva no banco de dados
    expenses_collection.insert_one(expense_dict)
    
    # 2. Arranca o "_id" do MongoDB e transforma em um "id" de texto puro
    expense_dict["id"] = str(expense_dict.pop("_id"))
    
    # 3. Devolve o dicionário limpo para o Frontend
    return expense_dict

@app.get("/expenses")
def get_expenses(current_user: dict = Depends(auth.get_current_user)):
    # Busca todas as despesas deste usuário
    expenses = list(expenses_collection.find({"user_id": current_user["id"]}))
    
    # Limpa o _id de cada uma delas também!
    for exp in expenses:
        exp["id"] = str(exp.pop("_id"))
        
    return expenses

@app.delete("/expenses/{id}")
def delete_expense(id: str, current_user: dict = Depends(auth.get_current_user)):
    result = expenses_collection.delete_one({"_id": ObjectId(id), "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Despesa não encontrada")
    return {"message": "Despesa deletada"}

# --- CATEGORIES ROUTES ---
@app.post("/categories")
def create_category(category: models.CategoryCreate, current_user: dict = Depends(auth.get_current_user)):
    cat_dict = category.dict()
    cat_dict["user_id"] = current_user["id"]
    
    # 1. Salva no banco (Aqui o PyMongo injeta o "_id" como objeto dentro do cat_dict)
    categories_collection.insert_one(cat_dict)
    
    # 2. O TRUQUE: Arrancamos o "_id" (objeto) com o pop() e criamos a chave "id" (texto)
    cat_dict["id"] = str(cat_dict.pop("_id"))
    
    # Agora o cat_dict está 100% limpo, só com textos e números!
    return cat_dict

@app.get("/categories")
def get_categories(current_user: dict = Depends(auth.get_current_user)):
    # Busca todas as categorias deste usuário
    categories = list(categories_collection.find({"user_id": current_user["id"]}))
    
    # Limpa o _id de cada uma delas antes de devolver pro Frontend
    for cat in categories:
        cat["id"] = str(cat.pop("_id"))
        
    return categories

# --- REPORTS ROUTES ---
@app.get("/reports/categories")
def get_category_reports(current_user: dict = Depends(auth.get_current_user)):
    pipeline = [
        {"$match": {"user_id": current_user["id"]}},
        {"$group": {"_id": "$category_id", "total": {"$sum": "$amount"}}}
    ]
    report = list(expenses_collection.aggregate(pipeline))
    
    formatted_report = []
    for item in report:
        cat = categories_collection.find_one({"_id": ObjectId(item["_id"])})
        cat_name = cat["name"] if cat else "Outros"
        formatted_report.append({"category": cat_name, "total": item["total"]})
        
    return formatted_report