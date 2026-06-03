"""

"""
import json
import logging

from functools import cached_property

from .resource import Resource

from ..exceptions import BlueprintLoaderError

log = logging.getLogger("systogony")


class Host(Resource):

    def __init__(self, env, host_spec):

        # Resource identity
        self.resource_type = "host"
        self.shorthand_type_matches = [
            "host", "machine", "system", "server", "device", "dev"
        ]
        self.name = host_spec['name']
        self.fqn = tuple([("host", self.name)])

        # Call Resource.__init__
        super().__init__(env, host_spec)

        # Other attributes
        self.groups = host_spec.get('groups', [])
        if "os" in host_spec:
            self.groups.append(host_spec['os'])
        if "device" in host_spec:
            self.groups.append(host_spec['device'])

        self.spec_var_ignores.extend(['groups'])
        # self.extra_vars = {}  # default

        self.ports = {'any': "*"}

    def prep_associations(self):
        """
        Called after __init__ to establish this object's
        connection points with the resource graph

        """
        # Self
        self.hosts = {self.fqn: self}

        # Registries for future population
        self.interfaces = {}
        self.service_instances = {}
        self.acls = {'ingress': {}, 'egress': {}, 'owned': {}}

        self.default_interface = None

    @property
    def networks(self):
        """Network association via interfaces"""
        return self.get_associated_resources('interfaces', 'networks')

    @property
    def services(self):
        """Service associations via service_instances"""
        return self.get_associated_resources('service_instances', 'services')

    @property
    def listeners(self):
        """Listener associations via service_instances"""
        return self.get_associated_resources('service_instances', 'listeners')


    @property
    def introspect(self):

        return {
            'name': self.name,
            'short_fqn': self.short_fqn_str,
            'default_iface': self.default_iface.short_fqn_str,
            'interfaces': self.short_fqns_strs(self.interfaces),
            'networks': self.short_fqns_strs(self.networks),
            'services': self.short_fqns_strs(self.services),
            'svc_instances': self.short_fqns_strs(self.service_instances),
            'vars': self.vars
        }

    @property
    def default_iface(self):

        # Record claims to being default interface
        # Prioritize claims on host, then which network,
        default_claims = {'hosts': [], 'net': []}
        for iface in self.interfaces.values():
            if 'default' in iface.spec:
                default_claims['hosts'].append(iface)
            if iface.network.claims_default or len(self.interfaces) == 1:
                default_claims['net'].append(iface)

        # Evaluate equally-prioritized claims to default interface
        # Error if ambiguous
        def select_claim(claims):
            if not claims:
                return None

            if len(claims) == 1:
                return claims[0]

            if len(claims) > 1:
                raise BlueprintLoaderError(' '.join([
                    "Ambiguous default interface for",
                    f"{self.name}: {claims}"
                ]))

        # Prioritize claims to default interface
        default = (
            select_claim(default_claims['hosts'])
            or select_claim(default_claims['net'])
        )
        if not default:
            raise BlueprintLoaderError(
                f"Unknown default interface for {self.name}"
            )

        for iface in self.interfaces.values():
            iface.is_default_iface = True if iface == default else False
        
        return default


    @cached_property
    def mounts(self):

        mounts = []
        mounts.extend(self.spec.get('mounts', []))
        for inst in self.service_instances.values():
            mounts.extend(inst.spec.get('mounts', []))

        return mounts

    @property
    def firewall_rules(self):

        rules = {}
        for iface in self.interfaces.values():
            rules.update(iface.firewall_rules)
        log.debug("Firewall Rules")
        log.debug(rules)
        return rules


    @property
    def extra_vars(self):

        extra_vars = {
            'service_instances': {
                inst.name: inst.vars
                for inst in self.service_instances.values()
            },
            'network_interfaces': {
                iface.short_fqn_str: iface.vars
                for iface in self.interfaces.values()
            },
            'mounts': self.mounts,
            #'rules': rules
        }

        return extra_vars

    def get_interfaces_data(self):

        ifaces_data = []

        # Create and register interfaces
        for iface_net_name, iface_spec in self.spec.get('interfaces', {}).items():
            iface_spec = iface_spec or {}
            iface_spec['name'] = self.name

            log.debug(
                 f"Generating interface {iface_net_name}.{self.name}"
                f" with spec: {json.dumps(iface_spec)}"
            )

            networks = self.env.get_shorthand_matches(f"network.{iface_net_name}")
            # Error if no matching network
            if not networks:
                # No such network for host
                raise BlueprintLoaderError(
                     f"No such network for {self.short_fqn_str}:"
                    f" {iface_net_name}"
                )
            # Error if multiple matches - not sure this is possible
            if len(networks) > 1:
                # Too many matching networks
                raise BlueprintLoaderError(
                      "Too many matching networks"
                    f" for {iface_net_name} in {self.short_fqn_str}"
                )

            ifaces_data.append((iface_spec, networks[0].network))

        return ifaces_data


    def _get_extra_serial_data(self):

        return {
            'interfaces': {
                str(iface.fqn): iface.serialized
                for iface in self.interfaces.values()
            }, #self._fqn_str_list(self.interfaces),
            'service_instances': [
                str(fqn)
                for fqn in self.service_instances
                #for inst in inst_list
            ]
        }


