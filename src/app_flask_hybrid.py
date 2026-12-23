"""
Web interface and REST API for the hybrid RAG system.

Run with: python src/app_flask_hybrid.py
Then open: http://localhost:5000
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from src.app_v3_hybrid import HybridRAGApp

EXAMPLES = [
    "What is RAG?",
    "Which UI framework was chosen?",
    "List all decisions",
    "Show me all rules",
    "What warnings exist?",
]


def create_app() -> Flask:
    """Create the Flask app and load the project notes."""
    load_dotenv()
    app = Flask(__name__)
    app.json.ensure_ascii = False
    rag = HybridRAGApp()
    rag.initialize_data()

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/stats")
    def stats():
        return jsonify(
            total_queries=rag.query_count,
            query_types={
                "semantic": rag.semantic_queries,
                "structured": rag.structured_queries,
                "hybrid": rag.hybrid_queries,
            },
        )

    @app.get("/api/examples")
    def examples():
        return jsonify(examples=EXAMPLES)

    @app.route("/api/query", methods=["GET", "POST"])
    def query():
        if request.method == "POST":
            data = request.get_json(silent=True)
            text = data.get("query") if isinstance(data, dict) else None
        else:
            text = request.args.get("q")
        if not isinstance(text, str) or not text.strip():
            return jsonify(error="Missing query"), 400

        try:
            result = rag.process_query(text.strip())
        except Exception:
            app.logger.exception("Query failed")
            return jsonify(error="The query could not be processed"), 500

        if result["structured_results"]:
            result["structured_results"] = {
                name: value.to_dict() for name, value in result["structured_results"].items()
            }
        return jsonify(result)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
