

from .blueprint import Blueprint

from .constructor import Constructor

from ..environment import Environment


class EnvironmentConstructor(Constructor):


    def __init__(self, config):

        env = Environment(config)

        super().__init__(config, Blueprint(env), env, Environment)

        self.specs = {
            'hosts': {},
            'networks': {},
            'interfaces': {},
            'services': {},
            'service_instances': {},
            'listeners': {}
        }

    def regularize(self):
        """

        """ 


    def populate(self):


        self.blueprint.populate_env_hosts()
        self.blueprint.populate_env_networks()
        self.blueprint.populate_env_interfaces()
        self.blueprint.populate_env_services()
        self.blueprint.populate_env_service_instances()
        self.blueprint.populate_env_listeners()
        #self.blueprint.populate_env_acls()

        self.vars = self.blueprint['vars']