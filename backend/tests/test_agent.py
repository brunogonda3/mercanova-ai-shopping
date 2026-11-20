"""Tests del bucle del agente con un modelo falso (no llama a ningún servicio)."""
import pytest

pytest.importorskip("langchain_core")

from langchain_core.messages import AIMessage  # noqa: E402

from app.assistant import agent, search  # noqa: E402
from app.services import cart as cart_service  # noqa: E402


class FakeLLM:
    """Devuelve respuestas guionadas, una por llamada."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def bind_tools(self, tools, **kwargs):
        self.tool_names = [t.name for t in tools]
        return self

    def invoke(self, messages):
        self.calls.append(list(messages))
        return self.responses.pop(0)


def call(name, args, i="1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": i}])


@pytest.fixture(autouse=True)
def no_embeddings(monkeypatch):
    monkeypatch.setattr(search, "semantic_rank", lambda *a, **k: None)


def test_agent_runs_tool_and_answers(conn):
    cart_id = cart_service.create_cart(conn)
    llm = FakeLLM([call("search_products", {"query": "mouse", "category": "Mice"}),
                   AIMessage(content="Te recomiendo estos mouse.")])
    out = agent.run_agent(conn, "s1", cart_id, "Quiero un mouse", llm=llm)
    assert out["reply"] == "Te recomiendo estos mouse."
    assert out["tools_used"] == ["search_products"]
    assert out["products"] and all(p["category"] == "Mice" for p in out["products"])
    # el resultado de la tool le llegó al modelo
    assert "Mice" in llm.calls[1][-1].content


def test_agent_has_no_confirm_tool(conn):
    llm = FakeLLM([AIMessage(content="Hola")])
    agent.run_agent(conn, "s1", cart_service.create_cart(conn), "hola", llm=llm)
    assert not [n for n in llm.tool_names if "confirm" in n]


def test_unknown_tool_is_reported_to_model(conn):
    llm = FakeLLM([call("confirm_checkout", {"token": "x"}),
                   AIMessage(content="No puedo confirmar compras.")])
    out = agent.run_agent(conn, "s1", cart_service.create_cart(conn), "confirmá", llm=llm)
    assert "no existe" in llm.calls[1][-1].content
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
    assert out["reply"] == "No puedo confirmar compras."


def test_max_steps_gives_friendly_reply(conn):
    llm = FakeLLM([call("view_cart", {}, str(i)) for i in range(20)])  # nunca responde
    out = agent.run_agent(conn, "s1", cart_service.create_cart(conn), "?", llm=llm)
    assert "otra forma" in out["reply"]


def test_llm_failure_is_handled(conn):
    class Broken(FakeLLM):
        def invoke(self, messages):
            raise RuntimeError("rate limit")
    out = agent.run_agent(conn, "s1", cart_service.create_cart(conn), "hola", llm=Broken([]))
    assert "no está disponible" in out["reply"]


def test_history_is_saved_and_reused(conn):
    cart_id = cart_service.create_cart(conn)
    agent.run_agent(conn, "s9", cart_id, "Busco auriculares",
                    llm=FakeLLM([AIMessage(content="¿Para qué los vas a usar?")]))
    llm = FakeLLM([AIMessage(content="Perfecto.")])
    agent.run_agent(conn, "s9", cart_id, "Para correr", llm=llm)
    contents = [m.content for m in llm.calls[0]]
    assert "Busco auriculares" in contents and "¿Para qué los vas a usar?" in contents
    assert len(agent.load_history(conn, "s9")) == 4


def test_shown_products_are_remembered_for_next_turn(conn):
    cart_id = cart_service.create_cart(conn)
    agent.run_agent(conn, "s7", cart_id, "mouse", llm=FakeLLM([
        call("search_products", {"query": "mouse", "category": "Mice"}),
        AIMessage(content="Estos son algunos.")]))
    llm = FakeLLM([AIMessage(content="Ok.")])
    agent.run_agent(conn, "s7", cart_id, "compará los dos primeros", llm=llm)
    context = " ".join(m.content for m in llm.calls[0])
    assert "Productos mostrados" in context and "id " in context
    # el contexto interno no se devuelve en el historial visible
    assert all(m["role"] != "context" for m in agent.load_history(conn, "s7"))


def test_add_to_cart_via_agent_marks_cart_changed(conn):
    cart_id = cart_service.create_cart(conn)
    pid = conn.execute(
        "SELECT p.product_id FROM products p JOIN inventory i USING(product_id) "
        "WHERE p.active=1 GROUP BY p.product_id HAVING SUM(i.available_qty)>3").fetchone()[0]
    llm = FakeLLM([call("add_to_cart", {"product_id": pid, "quantity": 2}),
                   AIMessage(content="Listo, lo agregué.")])
    out = agent.run_agent(conn, "s1", cart_id, "agregalo", llm=llm)
    assert out["cart_changed"] is True
    assert cart_service.get_cart(conn, cart_id)["items"][0]["quantity"] == 2


def test_malformed_tool_call_is_retried(conn):
    class Flaky(FakeLLM):
        def invoke(self, messages):
            if not getattr(self, "failed", False):
                self.failed = True
                raise RuntimeError("Error code: 400 - tool_use_failed")
            return super().invoke(messages)
    out = agent.run_agent(conn, "s1", cart_service.create_cart(conn), "hola",
                          llm=Flaky([AIMessage(content="¡Hola!")]))
    assert out["reply"] == "¡Hola!"


def test_internal_ids_are_removed_from_reply(conn):
    out = agent.run_agent(conn, "s1", cart_service.create_cart(conn), "hola", llm=FakeLLM(
        [AIMessage(content="Te recomiendo Nimbus Studio 14 (id MN-LAP-0018), sin stock.")]))
    assert "MN-LAP" not in out["reply"]
    assert "Nimbus Studio 14" in out["reply"]


def test_cards_only_for_named_products_even_with_special_spaces(conn):
    cart_id = cart_service.create_cart(conn)
    first = None

    class Capture(FakeLLM):
        def invoke(self, messages):
            nonlocal first
            if len(self.calls) == 1:  # ya se ejecutó la búsqueda
                import json
                first = json.loads(messages[-1].content)["results"][0]["name"]
                self.responses = [AIMessage(content=f"Te recomiendo {first.replace(' ', chr(0x202f))}.")]
            return super().invoke(messages)

    out = agent.run_agent(conn, "s1", cart_id, "mouse", llm=Capture([
        call("search_products", {"query": "mouse", "category": "Mice", "limit": 5})]))
    assert [p["name"] for p in out["products"]] == [first]
