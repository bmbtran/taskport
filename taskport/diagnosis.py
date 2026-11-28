"""Small evidence-based compatibility diagnosis, independent of task IDs."""
import ast
from collections import Counter


def _expects_archive(reward_source):
    tree = ast.parse(reward_source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare) or len(node.ops) != 1 or not isinstance(node.ops[0], ast.Eq):
            continue
        pairs = ((node.left, node.comparators[0]), (node.comparators[0], node.left))
        for lhs, rhs in pairs:
            if not isinstance(rhs, ast.Constant) or rhs.value != 'archive':
                continue
            if (isinstance(lhs, ast.Call) and isinstance(lhs.func, ast.Attribute)
                    and lhs.func.attr == 'get' and lhs.args
                    and isinstance(lhs.args[0], ast.Constant) and lhs.args[0].value == 'folder'):
                return True
    return False


def diagnose_archive_contract(reward_source, before_emails, after_emails, trace):
    if not _expects_archive(reward_source):
        return {'classification':'insufficient_evidence','evidence':[]}
    before = {email['id']:email for email in before_emails}
    after = {email['id']:email for email in after_emails}
    subject_counts = Counter(email['subject'] for email in before_emails)
    archived_subjects = {event['subject'] for event in trace
                         if event.get('action') == 'archive' and event.get('ok') is True}
    evidence = []
    for id_, previous in before.items():
        current = after.get(id_)
        if (current and previous['subject'] in archived_subjects
                and subject_counts[previous['subject']] == 1
                and previous.get('folder') == 'inbox'
                and current.get('folder') not in ('inbox','archive')):
            evidence.append({'id':id_, 'before':'inbox', 'after':current['folder'], 'expected':'archive'})
    return {'classification':'app_reward_contract_mismatch' if evidence else 'insufficient_evidence',
            'evidence':evidence}
