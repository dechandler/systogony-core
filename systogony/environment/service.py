"""


"""
import logging

from .resource import Resource
from .service_instance import ServiceInstance

from ..exceptions import BlueprintLoaderError, MissingServiceError

log = logging.getLogger("systogony")

class Service(Resource):


    def __init__(self, env, svc_spec, defaults=None):
        """
        Setup identity and discoverability with minimal
        upfront interconnection

        """
        # Save arguments not fed into super
        self.defaults = defaults or {}  # env.config['defaults']

        # Resource identity
        self.resource_type = "service"
        self.shorthand_type_matches = ["service", "svc"]
        self.name = svc_spec['name']
        self.fqn = (("service", self.name),)

        # Call Resource.__init__
        super().__init__(env, svc_spec)

        # Lineage for walking up and down the heirarchy
        self.parents = []

        # Other attributes
        self.port_overrides = self.spec.get('ports', False)
        #self.ports = self.spec.get('ports', {})

        #self.spec_var_ignores.extend(['ports'])

        # Initialize completion marker for host resolution
        self.hosts_complete = False

    def prep_associations(self):
        """
        Called after __init__ to establish this object's
        connection points with the resource graph

        """
        # Self
        self.services = {self.fqn: self}

        # Registries for future population
        self.service_instances = {}
        self.acls = {'ingress': {}, 'egress': {}, 'forward': {}, 'owned': {}}

    @property
    def hosts(self):
        """Host associations via service_instances"""
        return self.get_associated_resources('service_instances', 'hosts')

    @property
    def networks(self):
        """Top-level network associations via interfaces"""
        return {
            iface.network.network.fqn: iface.network.network
            for iface in self.interfaces.values()
        }

    @property
    def interfaces(self):
        """Interface associations via service_instances"""
        return self.get_associated_resources('service_instances', 'interfaces')

    @property
    def listeners(self):
        """Listener associations via service_instances"""
        return self.get_associated_resources('service_instances', 'listeners')


    @property
    def introspect(self):

        return {
            'name': self.name,
            'short_fqn': self.short_fqn_str,
            'service_instances': self.short_fqns_strs(self.service_instances),
            'vars': self.vars

        }


    @property
    def ports(self):

        if self.port_overrides in [None, {}, []]:
            return {}
        if type(self.port_overrides) == dict:
            return self.port_overrides

        ports = {
            name: num for name, num
            in (self.var_inheritance.get('ports') or {}).items()
        }

        if self.port_overrides == False:
            return { name: num for name, num in ports.items() }

        if type(self.port_overrides) == list:
            return {
                name: num for name, num
                in ports.items()
                if name in self.port_overrides
            }


    def _get_extra_serial_data(self):

        return {
            'service_instances': [
                str(fqn)
                for fqn in self.service_instances
                #for inst in inst_list
            ]


            #self._fqn_str_list(self.service_instances),
            #'allows': self.allows
        }


    @property
    def var_inheritance(self):

        parent = self.spec.get('service')
        log.debug(f"{self.name} inherits from {parent}")

        if not parent:
            self.spec['service'] = self.name
            if self.name in self.defaults:
                inherited = self.defaults[self.name]
            else:
                inherited = {}

        elif parent in self.defaults:
            self.spec['service'] = parent
            inherited = self.defaults[parent]

        elif parent in self.env.blueprint['services']:
            if parent == self.name:
                inherited = {}
            else:
                inherited = self.env.services[('service', parent)].vars
        else:
            raise MissingServiceError("")

        log.debug(f"{self.name} inherits from {parent}: {inherited}")

        return {
            k: v for k, v
            in inherited.items()
        }


    @property
    def vars(self):

        log.debug("SERVICE VARS")
        rvars = {
            k: v for k, v
            in self.var_inheritance.items()
        }
        log.debug(f"  Inheriting: {rvars}")
        rvars.update(self.spec)

        return {
            k: v for k, v in rvars.items()
            if k not in self.spec_var_ignores
        }


    def get_instances_data(self):

        instances = []
        for shorthand, overrides in self.spec.get('hosts', {}).items():
            overrides = overrides or {}
            try:
                matches = self.env.get_shorthand_matches(shorthand)
            except BlueprintLoaderError:
                log.error(f"BlueprintLoaderError for {self.name}: {shorthand}")
                raise BlueprintLoaderError(f'No match for shorthand "{shorthand}" under service hosts {self.name}')

            host_names = []
            for match in matches:
                for host in match.hosts.values():
                    if not match.hosts:
                        return False
                    host_names.append(host.name)
                    inst_spec = {'name': host.name, **overrides}
                    instances.append((inst_spec, host))

        self.hosts_complete = True
        log.info(f"Hosts running {self.name}: {', '.join(host_names)}")

        return instances


    def handle_access(self):

        for shorthand, overrides in self.spec.get('access', {}).items():
            for match in self.env.get_shorthand_matches(shorthand):
                for host in match.hosts.values():
                    for inst in self.service_instances.values():
                        host.allows[inst.host.fqn] = {
                            'host': inst.host, 'overrides': overrides
                        }
