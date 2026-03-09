"""



"""
import os
import re
import sys

from .cli import CliInterface
from ..api import AnsibleApi


class AnsibleCli(CliInterface):


    def __init__(self, config):
        """
        In the main run of systogony, config is a custom class that
        gives a quasai-dict interface, but a normal dict can be passed
        in here. The following keys are needed:
        - ansible_dir (str)
        - ask_become_pass (bool)
        - ask_vault_pass (bool)
        - environments (dict of dicts)
        - default_env (str)

        """
        super().__init__(config)

        self.operations = {
            'ansible-playbook': {
                'aliases': ['run'],
                'handler': self.run_playbook,
                'help': "Run ansible-playbook with the configured context"
            }

        }
        self.no_args_operation = 'help'
        self.no_matching_args_operation = 'run'

    def run_playbook(self, args):

        api = AnsibleApi(self.config)
        api.run_playbook(os.path.abspath(sys.argv[0]), args)
