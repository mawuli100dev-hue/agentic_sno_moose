# tests/test_agent_refactor.py

import importlib


def test_runtime_module_exposes_agent_entrypoint():
    runtime = importlib.import_module("agent.runtime")
    assert hasattr(runtime, "DustAgent")
    assert hasattr(runtime, "executer_agent_stream")


def test_tool_definitions_include_expected_tools():
    tools_module = importlib.import_module("agent.tools")
    tool_names = {tool["function"]["name"] for tool in tools_module.build_tool_schemas()}
    assert {"get_dust_region_map", "get_dust_map_masked_by_shapefile"} <= tool_names
