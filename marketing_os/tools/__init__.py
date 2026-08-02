from .sendgrid_email import register_sendgrid_tools
from .marketo_tools import register_marketo_tools


def register_all_tools(registry):
    register_sendgrid_tools(registry)
    register_marketo_tools(registry)