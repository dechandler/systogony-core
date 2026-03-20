from .resource import Resource
from .service_instance import ServiceInstance

from ..exceptions import BlueprintLoaderError, MissingServiceError, NotReadySignal

log = logging.getLogger("systogony")


class Listener(Resource):

    def __init__(self, env, interface, service_instance):

        log.info(f"New Listener: {svc_spec['name']}")
        log.debug(f"    Spec: {json.dumps(svc_spec)}")

        self.resource_type = "listener"
        self.shorthand_type_matches = ["listener", "ports"]

        self.interface = interface
        self.service_instance = service_instance

        super().__init__(env, {'name': service_instance.name})

        self.fqn = tuple([*interface.fqn, service_instance.fqn[-1]])


        # Associated resources by type
        self.hosts = interface.hosts
        self.interfaces = {interface.fqn: interface}
        self.networks = interface.networks
        self.services = service_instance.services
        self.service_instances = {service_instance.fqn: service_instance}
        self.listeners = {self.fqn: self}
        self.acls = {'ingress': {}, 'egress': {}}

        # Lineage for walking up and down the heirarchy
        self.parents = [interface, service_instance]
        self.children = self.service_instances


        # Other attributes
        self.port_overrides = self.spec.get('ports', False)
        #self.ports = self.spec.get('ports', {})

        self.ports = service_instance.ports

        #self.spec_var_ignores.extend(['ports'])
        # self.extra_vars = {}  # default

        log.debug(f"Service data: {json.dumps(self.serialized, indent=4)}")

    @property
    def introspect(self):
        return {
            'name': self.name,
            'short_fqn': self.short_fqn_str,
            'parents': [r.short_fqn_str for r in self.parents.values()],
            'hosts': [r.short_fqn_str for r in r.hosts.values()],
            'interfaces': [r.short_fqn_str for r in self.interfaces.values()],
            'acls': {
                'ingress': [r.short_fqn_str for r in self.acls['ingress'].values()],
                'egress': [r.short_fqn_str for r in self.acls['egress'].values()],
            },
            'vars': self.vars
        }
