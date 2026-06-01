
import json
import logging
import os

from functools import cached_property

import yaml

#from ..environment import Acl

from ..exceptions import (
    BlueprintLoaderError,
    # NonMatchingPathSignal,
    # MissingServiceError,
    # NotReadySignal
)


log = logging.getLogger("systogony")


class Environment:

    def __init__(self, config):

        self.config = config
        self.log = config.log

        #self.query = ResourceShorthandQuery(self)

        (
            self.names,
            self.hosts, self.host_groups,
            self.networks, self.interfaces,
            self.services, self.service_instances,
            self.listeners, self.acls,
        ) = {}, {}, {}, {}, {}, {}, {}, {}, {}


    @property
    def resources(self):

        return {
            **self.networks,
            **self.hosts,
            **self.interfaces,
            **self.services,
            **self.service_instances,
            **self.listeners,
            **self.acls
        }

    @property
    def introspect(self):

        return {
            'networks': [ r.introspect for r in self.networks.values() ],
            'hosts': [ r.introspect for r in self.hosts.values() ],
            'interfaces': [ r.introspect for r in self.interfaces.values() ],
            'services': [ r.introspect for r in self.services.values() ],
            'service_instances': [ r.introspect for r in self.service_instances.values() ],
            'listeners': [ r.introspect for r in self.listeners.values() ],
            'acls': [ r.introspect for r in self.acls.values() ],
        }

    def register(self, resource):

        if resource.name not in self.names:
            self.names[resource.name] = []
        self.names[resource.name].append(resource)
        #self.resources[resource.fqn] = resource
        registries = {
            'host': self.hosts,
            'interface': self.interfaces,
            'network': self.networks,
            'service': self.services,
            'service_instance': self.service_instances,
            'listener': self.listeners,
            'acl': self.acls
        }
        registries[resource.resource_type][resource.fqn] = resource

    def get_single_shorthand_match(self, shorthand_str):

        matches = self.get_shorthand_matches(shorthand_str)

        # Error if multiple results when single specified
        if len(matches[rtype]) != 1:
            raise BlueprintLoaderError(
                f"Too many equal-priority matches for {shorthand_str}: "
                ', '.join([ m.short_fqn_str for m in matches.values() ])
            )

        return [ m for m in matches.values() ][0]

    def get_shorthand_matches(self, shorthand_str):

        self.log.debug(f"Shorthand Lookup: {shorthand_str}")

        # Split shorthand on . to 
        shorthand = shorthand_str.split('.')

        # The last segment of the shorthand must explicitly
        #   match the name of the resource, so get
        #   each resource with that name
        name = shorthand[-1]

        rtype_priority_order = [
            'interface',   # <net>.<host>
            'listener',    # <net>.<host>.<svc>
            'service_instance',  # <host>.<svc>
            'service',     # svc.name
            'host',       # host.name
            'network'  # network.name
        ]

        matches = { k: [] for k in rtype_priority_order }
        for resource in self.names.get(name, []):
            if resource.is_shorthand_match(shorthand):
                self.log.debug(f"Possible match: '{shorthand_str}' to {resource.name}")
                matches[resource.resource_type].append(resource)

        # Iterate resource type priorities and return a single resource
        for rtype in rtype_priority_order:
            if matches[rtype]:
                return matches[rtype]

        # Error if no matches for shorthand
        raise BlueprintLoaderError(f"No resource matching {shorthand_str}")

    def gen_acl(self, acl_spec, origin, sources, destinations):
        """


        Called from Resource._gen_acls_by_spec_type

        """
        Acl(self, acl_spec, origin, sources, destinations)
