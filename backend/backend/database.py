from pymongo import MongoClient

# Conectando ao MongoDB local (ajuste a URI se usar o MongoDB Atlas)
client = MongoClient("mongodb+srv://joaocoqueiro_db_user:18052006@cashly.l45yti2.mongodb.net/")
db = client["cashly_db"]

# Coleções
users_collection = db["users"]
expenses_collection = db["expenses"]
categories_collection = db["categories"]    