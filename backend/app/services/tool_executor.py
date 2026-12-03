
from sqlalchemy.orm import Session

from backend.app.services.tool_registry import TOOL_REGISTRY


def execute_tool(
    tool_name: str,
    arguments: dict,
    db: Session,
) -> dict:
    """
    Validate and execute a registered financial tool.
    """

    if not isinstance(tool_name, str) or tool_name not in TOOL_REGISTRY:
        return {
            "status": "error",
            "error": f"Unknown tool: {tool_name}",
        }

    if not isinstance(arguments, dict):
        return {
            "status": "error",
            "error": "Tool arguments must be a dictionary.",
        }

    tool = TOOL_REGISTRY[tool_name]

    parameters = tool["parameters"]
    function = tool["function"]

    allowed_parameters = set(parameters.keys())
    supplied_parameters = set(arguments.keys())

    unexpected_parameters = supplied_parameters - allowed_parameters

    if unexpected_parameters:
        return {
            "status": "error",
            "error": (
                "Unexpected parameters: "
                + ", ".join(sorted(unexpected_parameters))
            ),
        }

    required_parameters = {
        name
        for name, definition in parameters.items()
        if definition.get("required", False)
    }

    missing_parameters = required_parameters - supplied_parameters

    if missing_parameters:
        return {
            "status": "error",
            "error": (
                "Missing required parameters: "
                + ", ".join(sorted(missing_parameters))
            ),
        }

    try:
        result = function(db=db, **arguments)

        return {
            "status": "success",
            "tool": tool_name,
            "result": result,
        }

    except (ValueError, TypeError) as exc:
        return {
            "status": "error",
            "tool": tool_name,
            "error": str(exc),
        }

    except Exception:
        return {
            "status": "error",
            "tool": tool_name,
            "error": "The financial tool could not be executed.",
        }
