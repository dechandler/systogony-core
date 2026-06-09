"""


"""
from collections import defaultdict


from .constructor import Constructor

from ..environment import Host

class HostsConstructor(Constructor):

    def __init__(self, env, spec):


        self.resource_type = "host"
        self.EnvResourceClass = Host

        super().__init__(env, spec)

        self.regularize()
        self.populate()


    def regularize_one(self, host_name, host_spec):

        spec = super().regularize_one(host_name, host_spec)
        spec.update({
            'interfaces': host_spec.get('interfaces') or {},
            'groups': [*host_spec.get('groups', [])],
            'mounts': host_spec.get('mounts') or {},
        })

        # Fill out interface data
        for net_shorthand, iface_spec in spec['interfaces'].items():
            if not iface_spec:
                spec['interfaces'][net_shorthand] = {}
                iface_spec = spec['interfaces'][net_shorthand]
            iface_spec['net_shorthand'] = net_shorthand
            iface_spec['parent_host'] = spec['long_name']

        # Vars that imply group membership
        if "os" in host_spec:
            spec['groups'].append(host_spec['os'])
        if "device" in host_spec:
            spec['groups'].append(host_spec['device'])

        # Filter and cordon extra vars
        self.regularize_vars(spec, host_spec)

        #spec['vars'].update({k: v for k, v in host_spec.items() if k not in spec})

        return spec


    def populate(self):

        groups = defaultdict(list)

        for name, spec in self.spec.items():
            host = self.populate_one(spec)

            for group_name in host.groups:
                groups[group_name].append(host)

        self.env.host_groups = {
            group_name: sorted(host_list)
            for group_name, host_list in groups.items()
        }
