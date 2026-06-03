
import ipaddress
import json
import logging

from functools import cached_property

from .resource import Resource
from ..exceptions import BlueprintLoaderError


log = logging.getLogger("systogony")


class Network(Resource):



    def __init__(self, env, net_spec, parent_net=None):


        # Save arguments not fed into super
        self.parent_net = parent_net

        # Resource identity
        self.name = net_spec['name']
        # late fqn construction
        self.resource_type = "network"
        self.shorthand_type_matches = ["network", "net", "subnet"]

        # Call Resource.__init__
        super().__init__(env, net_spec)

        # Lineage for walking up and down the heirarchy
        self.network_lineage = self.get_net_lineage(self)
        self.network = self.network_lineage[0]

        # Set late fqn
        self.fqn = tuple([
            ("network", net.name) for net in self.network_lineage
        ])

        # Other attributes
        self.claims_default = self.spec.get('default', True)
        self.net_type = self.spec['type']
        self.subnets = {}  # registry of Network
        # self.acls_forward = {}  # registry of Acl
        #self.acls = {'forward': {}}

        self.spec_var_ignores.extend([
            'subnets', 'cidr', 'cidr_prefix_offset', 'cidr_index',
            'type', 'router'
        ])
        # self.extra_vars  # property


        # Lineage for walking up and down the heirarchy
        self.parents = [] if self.parent_net is None else [self.parent_net]
        self.children = self.subnets



        self.ports = {'any': "*"}

        log.debug(f"Network data: {json.dumps(self.serialized, indent=4)}")

    def prep_associations(self):
        """
        Called after __init__ to establish this object's
        connection points with the resource graph

        """
        # Self
        self.networks = {self.fqn: self}

        self.interfaces = {}  # registry of Interface by .fqn
        # self.services  # property via service_instances
        # self.service_instances  # property via host if self in host ifaces

    def register(self):
        """
        Register this object with upstream objects

        """
        super().register()

        # Register to prior resources
        if self.parent_net:
            self.parent_net.subnets[self.name] = self

    @property
    def hosts(self):

        hosts = {}

        # direct hosts
        for host in self.env.host_groups.get(self.name, []):
            hosts[host.fqn] = host

        # include subnets
        for subnet in self.subnets.values():
            for host in subnet.hosts.values():
                hosts[host.fqn] = host

        return hosts

    @property
    def services(self):

        return {
            inst.service.fqn: inst.service
            for inst in self.service_instances.values()
        }

    @property
    def service_instances(self):

        return {
            inst.fqn: inst
            for inst in iface.host.service_instances.values()
            for iface in self.interfaces.values()
        }

    @property
    def listeners(self):

        listeners = {}
        for iface in self.interfaces.values():
            listeners.update(iface.listeners)

        return listeners


    @property
    def introspect(self):

        return {
            'name': self.name,
            'short_fqn': self.short_fqn_str,
            'cidr': self.cidr,
            'net_type': self.net_type,
            #'parent': net.parent,
            'hosts': [host.short_fqn_str for host in self.hosts.values()],
            'interfaces': [iface.short_fqn_str for iface in self.interfaces.values()],
            'subnets': [*self.subnets],
            'vars': self.vars
        }


    @cached_property
    def cidr(self):

        # Determine network CIDR
        if 'cidr' in self.spec:
            return self.spec['cidr']
        elif not self.parent_net:
            raise BlueprintLoaderError(f"No CIDR specified and no parent net for {self.name}")
        elif 'cidr_prefix_offset' in self.spec and self.parent_net.cidr:
            offset = self.spec['cidr_prefix_offset']
            new_prefix = int(self.parent_net.cidr.split('/')[1]) + offset
            return str(
                list(ipaddress.IPv4Network(
                    self.parent_net.cidr
                ).subnets(
                    new_prefix=new_prefix
                ))[self.spec['cidr_index']]
            )
        else:
            raise BlueprintLoaderError(f"No cidr or constructor: {self.name}")

    def get_subnets_data(self):

        subnets = []
        if self.net_type == "router":
            for name, subnet_spec in self.spec.get('subnets', {}).items():
                subnet_spec['name'] = name
                subnets.append(subnet_spec)
        if self.net_type == "isolation":
            network = ipaddress.ip_network(self.cidr)
            isolation_cidrs = list(network.subnets(new_prefix=30))
            for i, host in enumerate(self.hosts.values()):
                subnet_spec = {
                    'name': host.name,
                    'type': "isolated",
                    'cidr': str(isolation_cidrs[i + 1])  # skip first subnet
                }
                subnets.append(subnet_spec)

        return subnets


    # @property
    # def interfaces(self):

    #     ifaces = {}
    #     for host in self.hosts.values():
    #         ifaces.update(host.interfaces)
    #     return ifaces

    @property
    def addresses(self):

        return {self.fqn: [self.cidr]}


    def get_net_lineage(self, net):
        if not net.parent_net:
            return [net] 
        return [*self.get_net_lineage(net.parent_net), net]

    def _get_extra_serial_data(self):

        return {
            'network': str(self.network.fqn),
            'cidr': self.cidr,
            'subnets': {
                str(subnet.fqn): subnet.serialized
                for subnet in self.subnets.values()
            }
        }

    def add_host(self, host):

        self.hosts[host.fqn] = host
        if self.parent_net:
            self.parent_net.add_host(host)


    def generate_isolated_networks(self, group_host_names):

        if self.net_type != "isolation":
            return {}

        network = ipaddress.ip_network(self.cidr)
        isolation_cidrs = list(network.subnets(new_prefix=30))

        for i, host_name in enumerate(group_host_names):
            self.subnets[host_name] = Network(
                {
                    'name': host_name,
                    'type': "isolated",
                    'cidr': isolation_cidrs[i + 1]  # skip first subnet
                },
                self.env,
                parent_net=self
            )
            host = self.env.hosts[(('host', host_name),)]
            self.subnets[host_name].add_host(host)

        return self.subnets

