import os, json, shutil
import pymysql
from groq import Groq
from flask import Flask, request, render_template_string

app = Flask(__name__)
client = Groq()
MODEL = "openai/gpt-oss-20b"

def calculate(a, b, operation):
    a, b = float(a), float(b)
    if operation == "add":
        return a + b
    if operation == "subtract":
        return a - b
    if operation == "multiply":
        return a * b
    if operation == "divide":
        return a / b if b else "Cannot divide by zero"
    return "Invalid operation"

def server_status():
    disk = shutil.disk_usage("/")
    return {
        "CPU_load": os.getloadavg()[0],
        "Disk_used_GB": round(disk.used / 1024**3, 2),
        "Disk_free_GB": round(disk.free / 1024**3, 2)
    }

tools = [
    {"type":"function","function":{
        "name":"calculate",
        "description":"Perform arithmetic calculations",
        "parameters":{"type":"object","properties":{
            "a":{"type":"number"},
            "b":{"type":"number"},
            "operation":{"type":"string","enum":["add","subtract","multiply","divide"]}
        },"required":["a","b","operation"]}
    }},
    {"type":"function","function":{
        "name":"server_status",
        "description":"Check actual server CPU load and disk usage",
        "parameters":{"type":"object","properties":{}}
    }}
]

def agent(prompt):
    messages = [
        {"role":"system","content":"You are a system administration AI assistant. Always use the calculator tool for arithmetic and server_status for server information."},
        {"role":"user","content":prompt}
    ]
    response = client.chat.completions.create(
        model=MODEL, messages=messages,
        tools=tools, tool_choice="auto"
    ).choices[0].message

    used = []
    if response.tool_calls:
        messages.append(response)
        for call in response.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments)
            functions = {"calculate":calculate,"server_status":server_status}
            result = functions[name](**args)
            used.append(name)
            messages.append({
                "role":"tool",
                "tool_call_id":call.id,
                "name":name,
                "content":json.dumps(result)
            })
        response = client.chat.completions.create(
            model=MODEL, messages=messages
        ).choices[0].message

    return response.content, ", ".join(used) or "Direct response"

def database():
    return pymysql.connect(
        unix_socket="/var/run/mysqld/mysqld.sock",
        user="agentuser",
        password=os.environ["DB_PASSWORD"],
        database="agentic_db",
        autocommit=True
    )

@app.route("/", methods=["GET","POST"])
def home():
    answer = ""
    used = ""
    error = ""
    with database() as db:
        with db.cursor() as cursor:
            if request.method == "POST":
                prompt = request.form.get("prompt","").strip()[:1000]
                try:
                    if prompt:
                        answer, used = agent(prompt)
                        cursor.execute(
                            "INSERT INTO history(prompt,answer,tool_used) VALUES(%s,%s,%s)",
                            (prompt,answer,used)
                        )
                except Exception:
                    error = "Request failed. Please try again."
            cursor.execute("SELECT prompt,answer,tool_used FROM history ORDER BY id DESC LIMIT 10")
            history = cursor.fetchall()

    return render_template_string("""
    <html><head><title>Agentic AI System</title>
    <style>
    body{font-family:Arial;background:#eef3f8;padding:35px;color:#203247}
    main{max-width:850px;margin:auto;background:white;padding:30px;border-radius:14px}
    input{width:75%;padding:13px;border:1px solid #aaa;border-radius:6px}
    button{background:#1768ab;color:white;padding:13px;border:0;border-radius:6px}
    article{background:#eef5ff;padding:15px;margin-top:12px;border-radius:8px;white-space:pre-wrap}
    </style></head><body><main>
    <h1>Agentic AI Assistant</h1>
    <p>AWS Cloud | System and Network Administration</p>
    <form method="post">
    <input name="prompt" placeholder="Enter your instruction" required>
    <button>Run Agent</button>
    </form>
    <p>Try: Calculate 25 multiplied by 8, or check server disk usage.</p>
    {% if error %}<p>{{ error }}</p>{% endif %}
    {% if answer %}<article><b>AI Response:</b> {{ answer }}
    <br><b>Tool used:</b> {{ used }}</article>{% endif %}
    <h2>Execution History (MySQL)</h2>
    {% for row in history %}
    <article><b>Request:</b> {{ row[0] }}
    <br><b>Response:</b> {{ row[1] }}
    <br><b>Tool:</b> {{ row[2] }}</article>
    {% endfor %}
    </main></body></html>
    """, answer=answer, used=used, history=history, error=error)

