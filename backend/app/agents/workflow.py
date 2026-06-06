"""LangGraph workflow — orchestrates all 11 agents in the autonomous DS pipeline."""

from langgraph.graph import END, START, StateGraph

from app.agents.data_cleaning.agent import run_data_cleaning
from app.agents.eda.agent import run_eda
from app.agents.evaluation.agent import run_evaluation
from app.agents.explainability.agent import run_explainability
from app.agents.feature_engineering.agent import run_feature_engineering
from app.agents.hyperparameter.agent import run_hyperparameter_optimization
from app.agents.model_selection.agent import run_model_selection
from app.agents.planner.agent import run_planner
from app.agents.report_generation.agent import run_report_generation
from app.agents.state import PipelineState
from app.agents.training.agent import run_training
from app.core.logging import get_logger

logger = get_logger(__name__)


def _should_continue(state: PipelineState) -> str:
    """Route to END if any agent failed, otherwise continue pipeline."""
    if state.get("error") and state.get("failed_agent"):
        logger.error("pipeline_halted", agent=state["failed_agent"], error=state["error"])
        return "failed"
    return "continue"


def _route_after_planner(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_cleaning(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_eda(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_feature_eng(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_model_selection(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_training(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_hpo(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_evaluation(state: PipelineState) -> str:
    return _should_continue(state)


def _route_after_explainability(state: PipelineState) -> str:
    return _should_continue(state)


def build_pipeline() -> StateGraph:
    workflow = StateGraph(PipelineState)

    # Add all agent nodes
    workflow.add_node("planner", run_planner)
    workflow.add_node("data_cleaning", run_data_cleaning)
    workflow.add_node("eda", run_eda)
    workflow.add_node("feature_engineering", run_feature_engineering)
    workflow.add_node("model_selection", run_model_selection)
    workflow.add_node("training", run_training)
    workflow.add_node("hyperparameter_optimization", run_hyperparameter_optimization)
    workflow.add_node("evaluation", run_evaluation)
    workflow.add_node("explainability", run_explainability)
    workflow.add_node("report_generation", run_report_generation)
    workflow.add_node("pipeline_failed", _handle_failure)

    # Edges
    workflow.add_edge(START, "planner")
    workflow.add_conditional_edges("planner", _route_after_planner, {"continue": "data_cleaning", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("data_cleaning", _route_after_cleaning, {"continue": "eda", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("eda", _route_after_eda, {"continue": "feature_engineering", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("feature_engineering", _route_after_feature_eng, {"continue": "model_selection", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("model_selection", _route_after_model_selection, {"continue": "training", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("training", _route_after_training, {"continue": "hyperparameter_optimization", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("hyperparameter_optimization", _route_after_hpo, {"continue": "evaluation", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("evaluation", _route_after_evaluation, {"continue": "explainability", "failed": "pipeline_failed"})
    workflow.add_conditional_edges("explainability", _route_after_explainability, {"continue": "report_generation", "failed": "pipeline_failed"})
    workflow.add_edge("report_generation", END)
    workflow.add_edge("pipeline_failed", END)

    return workflow


def _handle_failure(state: PipelineState) -> PipelineState:
    logger.error("pipeline_failed_node", agent=state.get("failed_agent"), error=state.get("error"))
    return state


def create_compiled_pipeline():
    """Returns a compiled LangGraph pipeline ready to invoke."""
    graph = build_pipeline()
    return graph.compile()


# Singleton compiled pipeline
_pipeline = None


def get_pipeline():
    global _pipeline
    if _pipeline is None:
        _pipeline = create_compiled_pipeline()
    return _pipeline
