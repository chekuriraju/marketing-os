from .sendgrid_email import register_sendgrid_tools

def register_all_tools(registry):
    register_sendgrid_tools(registry)
