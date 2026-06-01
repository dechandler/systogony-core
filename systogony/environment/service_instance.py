"""


"""
import logging

from .resource import Resource

from ..exceptions import BlueprintLoaderError


log = logging.getLogger("systogony")


class ServiceInstance(Resource):
    """
    Instance of a service on a machine.

    """
    def __init__(self, env, inst_spec, service=None, host=None):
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

        # Resolve spec and ports between service and inst specs
        inst_spec = self.spec
        self.spec = {**self.service.vars}
        self.ports = self._resolve_ports(self.spec, inst_spec)
        self.spec.update(inst_spec)
        if 'ports' in self.spec:
            del self.spec['ports']

        # Other attributes
        self.spec_var_ignores.extend(['mounts', 'interfaces'])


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


    def _resolve_ports(self, svc_spec, inst_spec):
        """


        """
        svc_ports = svc_spec.get('ports', {})
        inst_ports = inst_spec.get('ports', {})


        # Set default override mode based on context
        if type(inst_ports) == dict:
            port_override_mode = (
                "update" if 'port_override_mode' not in inst_spec
                else inst_spec[port_override_mode]
            )
        elif type(inst_ports) == list:               
            port_override_mode = (
                "replace" if 'port_override_mode' not in inst_spec
                else inst_spec[port_override_mode]
            )


        # Error on invalid data type of 'ports' value in inst
        else:
            # Invalid data type for 'ports'
            raise BlueprintLoaderError(
                  "Invalid data type for 'ports'"
                f" in {self.short_fqn_str}:"
                f" {type(inst_ports).__name__}."
                 " Allowed: (dict, list)'"
            )

        # Error on invalid port_override_mode
        if port_override_mode not in ["replace", "update", None]:
            # Invalid 'port_override_mode'
            raise BlueprintLoaderError(
                  "Invalid 'port_override_mode'"
                f" in {self.short_fqn_str}:"
                f" {port_override_mode}."
                 ' (Allowed: "replace", "update")'
            )


        # If inst_ports is a list, resolve it to dict
        if type(inst_ports) == list:

            # Error on conflicting port_override_mode
            if port_override_mode != "replace":
                # Conflicting 'port_override_mode' with list-type 'ports'
                raise BlueprintLoaderError(
                      "Invalid 'port_override_mode'"
                     " with list-type 'ports'"
                    f" in {self.short_fqn_str}:"
                    f" {port_override_mode}."
                     ' (Allowed: "replace")'
                )

            # Generate ports dict by referencing specified named ports
            _inst_ports = {}
            for port_name in inst_ports:
                # Error on named port doesn't exist in svc_spec
                if port_name not in svc_ports:
                    # Unknown port name
                    raise BlueprintLoaderError(
                         f"Unknown port name"
                        f" in {self.short_fqn_str}:"
                        f" {port_name}"
                    )
                _inst_ports['port'] = svc_ports[port]
            inst_ports = _inst_ports


        # Return the instance ports only
        if port_override_mode == "replace":
            return inst_ports

        # Return service ports, updated with instance-specified ones
        elif port_override_mode == "update":
            ports = {**svc_ports}
            ports.update(inst_ports)
            return ports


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
