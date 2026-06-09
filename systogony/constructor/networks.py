

import ipaddress
import json

from collections import defaultdict

from .constructor import Constructor

from ..environment import Network

from ..exceptions import BlueprintLoaderError


class NetworksConstructor(Constructor):

    def __init__(self, env, spec):


        self.resource_type = "network"
        self.EnvResourceClass = Network

        self.networks = {}

        super().__init__(env, spec)

        self.regularize()
        #print(json.dumps(self.spec, indent=4))
        self.populate()

    def regularize(self):

        # Generate WAN pseudo-network
        if 'wan' not in self.spec:
            self.spec['wan'] = {
                'type': "wan",
                'cidr': "0.0.0.0/0"
            }

        # Recursively generate, regularize, and flatten network data
        for net_name, net_spec in self.spec.items():
            self.get_recursive_networks(net_name, net_spec, None)


        for spec in self.networks.values():
            del spec['subnets']
            if 'subnets' in spec['vars']:
                del spec['vars']['subnets']

        self.spec = self.networks


    def get_recursive_networks(self, name, original_spec, parent_full_name):
        
        original_spec = {**original_spec}
        original_spec['name'] = name
        original_spec['parent_full_name'] = parent_full_name
        spec = self.regularize_one(original_spec)
        self.networks[spec['full_name']] = spec

        subnets = self.get_subnets(spec)

        for subnet_name, subnet_spec in subnets.items():
            self.get_recursive_networks(
                subnet_name, subnet_spec, spec['full_name']
            )


    def regularize_one(self, net_spec):

        name = net_spec['name']
        spec = super().regularize_one(name, net_spec)

        parent_full_name = net_spec.get('parent_full_name')
        parent_spec = (
            self.networks.get(parent_full_name) if parent_full_name else {}
        )

        spec.update({
            'type': net_spec.get('type', "subnet"),
            'cidr': self.get_cidr(net_spec, parent_spec),
            'parent_full_name': parent_full_name,
            'full_name': (
                f"{parent_full_name}.{name}" if parent_full_name else name
            ),
            'subnets': net_spec.get('subnets', {})
        })
        if 'default' in net_spec:
            spec['default'] = net_spec['default']
        if 'domain' in net_spec:
            spec['domain'] = net_spec['domain']

        self.regularize_vars(spec, net_spec)


        return spec


    def get_cidr(self, net_spec, parent_spec):

        # Determine network CIDR
        if 'cidr' in net_spec:
            return net_spec['cidr']
        elif 'cidr_prefix_offset' in net_spec and parent_spec.get('cidr'):
            offset = net_spec['cidr_prefix_offset']
            new_prefix = int(parent_spec['cidr'].split('/')[1]) + offset
            return str(
                list(ipaddress.IPv4Network(
                    parent_spec['cidr']
                ).subnets(
                    new_prefix=new_prefix
                ))[net_spec['cidr_index']]
            )
        
        raise BlueprintLoaderError(f"No cidr or constructor: {net_spec['name']}")



    def get_subnets(self, net_spec):

        subnets = {}
        if net_spec['type'] == "router":
            for name, subnet_spec in net_spec.get('subnets', {}).items():
                subnet_spec.update({
                    'name': name,
                    'type': subnet_spec.get('type', "anonymous"),
                    'parent_full_name': net_spec['full_name']
                })

                spec = self.regularize_one(subnet_spec)
                subnets[spec['name']] = spec


        elif net_spec['type'] == "isolation":
            network = ipaddress.ip_network(net_spec['cidr'])
            isolation_cidrs = list(network.subnets(new_prefix=30))
            i = 0
            for host in self.env.hosts.values():
                if net_spec['name'].split('.')[-1] not in host.groups:
                    continue
                subnet_spec = {
                    'name': host.name,
                    'type': "isolated",
                    'cidr': str(isolation_cidrs[i + 1]),  # skip first subnet
                    'parent_full_name': net_spec['full_name']
                }
                i += 1
                spec = self.regularize_one(subnet_spec)
                subnets[spec['name']] = spec


        return subnets


    def populate(self):

        groups = defaultdict(list)

        for name, spec in self.spec.items():
            host = self.populate_one(spec)
