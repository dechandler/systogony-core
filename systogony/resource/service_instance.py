"""


"""
from .resource import Resource


class ServiceInstance(Resource):
    """
    Instance of a service on a machine.

    """
    def __init__(self, env, service, host, inst_spec=None):
        """
        Setup identity and discoverability with minimal
        upfront interconnection

        """
        # Save arguments not fed into super
        self.service = service
        self.host = host

        # Resource identity
        self.name = service.name
        self.fqn = tuple([*host.fqn, *service.fqn])
        self.resource_type = "service_instance"
        self.shorthand_type_matches = [
            "service-instance", "service_instance", "instance",
            "svc_inst", "svc-inst","inst",
            "service", "svc"
        ]

        # Call Resource.__init__
        super().__init__(env, inst_spec)

        # Lineage for walking up and down the heirarchy
        self.parents = [host, service]  # interfaces added in prep_associations()

        # Inherit/override spec and ports from service
        self.spec = {**self.service.vars}
        self.spec.update(self.spec or {})

        if 'ports' not in self.spec:
            self.ports = self.service.ports
        elif not self.spec['ports']:
            self.ports = {}
        elif type(self.spec['ports']) == dict:
            self.ports = self.spec['ports']
        elif type(self.port_overrides) == list:
            self.ports = {
                name: num for name, num
                in self.service.ports.items()
                if name in self.spec['ports']
            }

        # Other attributes
        self.spec_var_ignores.extend(['mounts', 'interfaces', 'ports'])

    def prep_associations(self):

        # Self
        self.service_instances = {self.fqn: self}

        # Direct connections
        self.hosts = {self.host.fqn: self.host}
        self.interfaces = (
            self._get_spec_interfaces(self.spec.get('interfaces', {}))
            or self._get_spec_interfaces(self.service.spec.get('interfaces', {}))
            or self.host.interfaces
        )
        self.parents.extend(self.interfaces.values())
        self.services = {self.service.fqn: self.service}

        # Registries for future population
        self.listeners = {}
        self.acls = {'ingress': {}, 'egress': {}, 'forward': {}, 'owned': {}}

    def register(self):
        """
        Register this object with upstream objects

        """
        super().register()

        # Register this resource
        self.service.service_instances[self.host.fqn] = self
        self.host.service_instances[self.service.fqn] = self
        for iface in self.interfaces.values():
            iface.service_instances[self.fqn] = self


    @property
    def networks(self):

        return {
            iface.network.network.fqn: iface.network.network
            for iface in self.interfaces.values()
        }

    @property
    def introspect(self):

        return {
            'name': self.name,
            'fqn': self.fqn,
            'short_fqn': self.short_fqn_str,
            'service': self.service.short_fqn_str,
            'host': self.host.short_fqn_str,
            'interfaces': [iface.short_fqn_str for iface in self.interfaces.values()],
            'networks': [net.short_fqn_str for net in self.networks.values()],
            'vars': self.vars
        }


    @property
    def extra_vars(self):

        extra_vars = {}
        extra_vars.update({
            'ports': self.ports,
            'interfaces': [
                # iface.network.name
                iface.network.network.name
                for iface in self.interfaces.values()
            ]
        })
        return extra_vars


    @property
    def ifaces_by_net_fqn(self):
        return {
            iface.network.network.fqn: iface
            for iface in self.host.interfaces.values()
        }


    def _get_extra_serial_data(self):

        return {
            'service': str(self.service.fqn),
            'host': str(self.host.fqn),
            'interfaces': str(self.interfaces),
            'ports': self.ports
        }


    def _get_spec_interfaces(self, ifaces_spec):
        interfaces = {}
        if not ifaces_spec:
            return interfaces


        for shorthand in ifaces_spec:
            matches = self.env.get_shorthand_matches(shorthand)
            for match in matches:
                for match_net in match.networks.values():
                    if match_net.fqn not in self.ifaces_by_net_fqn:
                        continue
                    iface = self.ifaces_by_net_fqn[match_net.fqn]
                    interfaces[iface.fqn] = iface

        return interfaces
