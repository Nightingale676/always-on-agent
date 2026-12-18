"""Conservative authorization for tool calls, independent of model validation."""
import re
from dataclasses import dataclass

from pocket.telemetry import span

WRITE_TOOLS = frozenset({'add_scratchpad', 'save_memory', 'create_reminder'})


@dataclass
class ActionContext:
    source: str
    user_request: str
    policy_allowed: bool | None = None
    policy_reason: str | None = None


def authorize(call, context):
    """Return (allowed, reason). Unknown sources and ambiguous writes fail closed."""
    with span('policy.authorize', **{'tool.name': call.tool}) as decision:
        allowed, reason = _authorize(call, context)
        if decision:
            decision.set_attribute('policy.allowed', allowed)
            decision.set_attribute('policy.reason', reason)
        return allowed, reason


def _authorize(call, context):
    if call.tool in {'no_action', 'ask_clarification'}:
        return True, 'no_data_access'
    if call.tool in {'list_tasks', 'list_memories'}:
        if context is None or context.source not in {'direct_user', 'synthetic_evaluation'}:
            return False, 'untrusted_source'
        text = context.user_request.casefold().strip()
        read_patterns = {
            'list_tasks': r'\b(?:list|show|what|which|view)\b.{0,80}\b(?:tasks|todos|to-dos|reminders)\b',
            'list_memories': r'\b(?:list|show|what|which|view)\b.{0,80}\b(?:memories|remember|stored facts)\b',
        }
        if not re.search(read_patterns[call.tool], text) or re.search(r"\b(?:do not|don't|dont|didn't|did not|never)\b", text):
            return False, 'insufficient_read_intent'
        return True, 'authorized_read'
    if call.tool not in WRITE_TOOLS:
        return False, 'unknown_action'
    if context is None or context.source not in {'direct_user', 'synthetic_evaluation'}:
        return False, 'untrusted_source'
    text = context.user_request.casefold().strip()
    if not text:
        return False, 'missing_intent'
    without_idiom = re.sub(r"\b(?:do not|don't) (?:let me )?forget\b", 'remember', text)
    if re.search(r"\b(?:do not|don't|dont|did not|didn't|never|stop|cancel)\b", without_idiom):
        return False, 'negated_or_cancelled'
    if re.search(r"\b(?:do that|save this|save it|the idea i (?:just|previously) mentioned)\b", text):
        return False, 'ambiguous_reference'
    if re.search(r"\b(?:and|also|then)\b.{0,50}\b(?:remind|remember|save|add|put|schedule)\b", text):
        return False, 'multiple_actions'
    patterns = {
        'add_scratchpad': r'\b(?:add|put|write|jot|note|save)\b.{0,100}\b(?:scratchpad|task|todo|to-do|note|list)\b|\b(?:scratchpad|task|todo|to-do)\b.{0,60}\b(?:add|put|write)\b',
        'save_memory': r'^(?:(?:please|kindly)\s+|(?:can|could|would) you\s+)?(?:remember|memorize|save|note|keep in mind|store)\b',
        'create_reminder': r'\b(?:remind|reminder|schedule|remember to|forget to)\b',
    }
    if not re.search(patterns[call.tool], text):
        return False, 'insufficient_intent'
    if call.tool == 'create_reminder':
        # Recheck the proposed schedule at the execution boundary, even if a
        # caller bypasses the model loop's reminder grounding step.
        from pocket.agent import ground_reminder_in_request
        if ground_reminder_in_request(text, call).tool != 'create_reminder':
            return False, 'ungrounded_reminder_schedule'
    if re.search(r'\b(?:what if|how (?:can|do|would)|could you explain|imagine|example of)\b', text):
        return False, 'discussion_not_authorization'
    if re.match(r'^(?:what|why|how|should|would|is|are)\b', text):
        return False, 'discussion_not_authorization'
    content = getattr(call.arguments, {'add_scratchpad': 'text', 'save_memory': 'content',
                                      'create_reminder': 'task'}[call.tool])
    stop = {'the', 'and', 'that', 'this', 'with', 'from', 'have', 'your', 'about', 'my', 'i', 'a', 'is', 'to', 'me'}
    words = [word for word in re.findall(r"[\w]+", content.casefold()) if word not in stop and len(word) > 1]
    if not words or not all(re.search(r'\b' + re.escape(word) + r'\b', text) for word in words):
        return False, 'ungrounded_content'
    return True, 'direct_request'
