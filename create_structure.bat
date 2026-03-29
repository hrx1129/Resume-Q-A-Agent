cd /d D:\简历问答Agent

mkdir data 2>nul
mkdir src 2>nul
mkdir src\agent 2>nul
mkdir src\retrieval 2>nul
mkdir src\utils 2>nul
mkdir src\web 2>nul
mkdir tests 2>nul
mkdir chroma_db 2>nul
mkdir logs 2>nul

type nul > .env.example
type nul > .gitignore
type nul > LICENSE
type nul > README.md
type nul > requirements.txt
type nul > setup.py

type nul > data\example_resume.pdf
type nul > data\my_info.txt

type nul > src\__init__.py
type nul > src\config.py
type nul > src\main.py

type nul > src\agent\__init__.py
type nul > src\agent\rag_agent.py
type nul > src\agent\prompt_templates.py

type nul > src\retrieval\__init__.py
type nul > src\retrieval\vector_store.py

type nul > src\utils\__init__.py
type nul > src\utils\pdf_loader.py
type nul > src\utils\text_cleaner.py
type nul > src\utils\deduplication.py

type nul > src\web\__init__.py
type nul > src\web\gradio_app.py

type nul > tests\__init__.py
type nul > tests\test_cleaner.py
type nul > tests\test_retrieval.py

echo 目录和文件已创建。