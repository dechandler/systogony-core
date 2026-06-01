
import json
import logging

from .resource import Resource
from .service_instance import ServiceInstance

from ..exceptions import BlueprintLoaderError, MissingServiceError, NotReadySignal

log = logging.getLogger("systogony")


class Listener(Resource):
    """
    The logical connection point between a service instance and
    an interface that it listens on. This is primarily to enable
    limiting communication over one network while allowing
    the same connection over a different network. 

    """
    def __init__(
            self, env, listener_spec, interface=None, service_instance=None
    ):
        """
        Setup identity and discoverability with minimal
        upfront interconnection

        """
        # Save arguments not fed into super
        self.interface = interface
        self.service_instance = service_instance

        # Resource identity
        self.name = service_instance.name
        self.fqn = tuple([*interface.fqn, service_instance.fqn[-1]])
        self.resource_type = "listener"
        self.shorthand_type_matches = ["listener", "ports"]

        # Call Resource.__init__
        super().__init__(env)

        # Lineage for walking up and down the heirarchy
        self.parents = [interface, service_instance]

        # Other attributes
        #self.port_overrides = self.spec.get('ports', False)
        #self.ports = self.spec.get('ports', {})

        self.ports = service_instance.ports

        #self.spec_var_ignores.extend(['ports'])
        # self.extra_vars = {}  # default

    def prep_associations(self):
        """
        Called after __init__ to establish this object's
        connection points with the resource graph

        """
        # Self
        self.listeners = {self.fqn: self}

        # Direct connections
        self.interfaces = {self.interface.fqn: self.interface}
        self.service_instances = {self.service_instance.fqn: self.service_instance}

        # Established but indirect associations
        self.networks = self.interface.networks
        self.hosts = self.interface.hosts
        self.services = self.service_instance.services

        # Registries for future population
        self.acls = {'ingress': {}, 'egress': {}, 'forward': {}, 'owned': {}}

    def register(self):
        """
        Register this object with upstream objects

        """
        super().register()

        # Register to prior resources
        for iface in self.interfaces.values():
            iface.listeners[self.fqn] = self
        for inst in self.service_instances.values():
            inst.listeners[self.fqn] = self


    @property
    def introspect(self):
        return {
            'name': self.name,
            'short_fqn': self.short_fqn_str,
            'parents': [p.short_fqn_str for p in self.parents],
            'hosts': self.short_fqns_strs(self.hosts),
            'interfaces': self.short_fqns_strs(self.interfaces),
            'ports': self.ports,
            'acls': {
                'ingress': self.short_fqns_strs(self.acls['ingress']),
                'egress': self.short_fqns_strs(self.acls['egress']),
            },
            'vars': self.vars
        }
