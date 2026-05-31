"""AgentTrace local observability - zero external dependencies."""
import functools
import time
import json
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime

# Local storage for traces
TRACES_DIR = Path(__file__).parent.parent / "traces"
TRACES_DIR.mkdir(exist_ok=True)

def write_trace(trace_data: Dict[str, Any]):
    """Write trace to local JSON file - your native dashboard."""
    trace_file = TRACES_DIR / f"trace_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{trace_data.get('run_id', 'unknown')}.json"
    with open(trace_file, 'w') as f:
        json.dump(trace_data, f, indent=2, default=str)

def trace_agent_run(name: str = None):
    """Decorator that logs to local files - no cloud, no API keys."""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            run_id = f"{func.__name__}_{int(time.time()*1000)}"
            start_time = time.time()
            
            # Extract query for logging
            query = "unknown"
            if len(args) > 0:
                if hasattr(args[0], 'question'):
                    query = args[0].question[:200]
                elif isinstance(args[0], str):
                    query = args[0][:200]
            
            trace = {
                "run_id": run_id,
                "name": name or func.__name__,
                "query": query,
                "start_time": start_time,
                "status": "running"
            }
            
            try:
                result = await func(*args, **kwargs)
                trace["status"] = "success"
                trace["end_time"] = time.time()
                trace["duration_ms"] = (trace["end_time"] - start_time) * 1000
                trace["answer_length"] = len(result[1]) if len(result) > 1 and result[1] else 0
                trace["chunks_count"] = len(result[0]) if len(result) > 0 else 0
                write_trace(trace)
                return result
            except Exception as e:
                trace["status"] = "error"
                trace["error"] = str(e)
                trace["end_time"] = time.time()
                write_trace(trace)
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            run_id = f"{func.__name__}_{int(time.time()*1000)}"
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                write_trace({
                    "run_id": run_id,
                    "name": name or func.__name__,
                    "start_time": start_time,
                    "end_time": time.time(),
                    "duration_ms": (time.time() - start_time) * 1000,
                    "status": "success"
                })
                return result
            except Exception as e:
                write_trace({
                    "run_id": run_id,
                    "name": name or func.__name__,
                    "status": "error",
                    "error": str(e)
                })
                raise
        
        return async_wrapper if functools.iscoroutinefunction(func) else sync_wrapper
    return decorator

# Simple HTML dashboard generator
def generate_dashboard():
    """Generate a static HTML dashboard from traces."""
    traces = []
    for trace_file in sorted(TRACES_DIR.glob("*.json"), reverse=True)[:100]:
        try:
            with open(trace_file) as f:
                traces.append(json.load(f))
        except:
            pass
    
    html = f'''
    <!DOCTYPE html>
    <html>
    <head><title>AgentTrace Dashboard</title><style>
        body {{ font-family: monospace; margin: 20px; background: #0a0a0a; color: #0f0; }}
        .trace {{ border: 1px solid #0f0; margin: 10px 0; padding: 10px; }}
        .success {{ background: #0a2a0a; }}
        .error {{ background: #2a0a0a; border-color: #f00; }}
        .query {{ font-weight: bold; }}
        pre {{ white-space: pre-wrap; }}
    </style></head>
    <body>
    <h1>🔍 AgentTrace - Local Dashboard</h1>
    <p>Total traces: {len(traces)}</p>
    {''.join(f'''
    <div class="trace {'success' if t.get('status')=='success' else 'error'}">
        <div class="query">📝 {t.get('query', 'N/A')[:100]}</div>
        <div>⏱️ Duration: {t.get('duration_ms', 0):.0f}ms</div>
        <div>📊 Status: {t.get('status')}</div>
        <div>📚 Chunks: {t.get('chunks_count', 'N/A')}</div>
        <div>📝 Answer length: {t.get('answer_length', 'N/A')} chars</div>
        <div>🕐 Time: {t.get('start_time', 'N/A')}</div>
    </div>
    ''' for t in traces[:50])}
    </body></html>
    '''
    
    dashboard_path = TRACES_DIR / "dashboard.html"
    dashboard_path.write_text(html)
    return dashboard_path