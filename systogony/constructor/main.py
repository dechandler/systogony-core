"""

"""
import json
import logging


from collections import defaultdict


from .blueprint import Blueprint

from .constructor import Constructor

from ..environment import (
    Environment, Host, Network, Interface, Service, ServiceInstance, Listener
)


log = logging.getLogger("systogony")


class EnvironmentConstructor(Constructor):


    def __init__(self, config):

        env = Environment(config)

        super().__init__(config, Blueprint(env), env, Environment)

        self.specs = {
            'hosts': {},
            'networks': {},
            'interfaces': {},
            'services': {},
            'service_instances': {},
            'listeners': {}
        }

    def regularize(self):
        """

        """ 


    def populate(self):


        self.populate_env_hosts()
        self.populate_env_networks()
        self.populate_env_interfaces()
        self.populate_env_services()
        self.populate_env_service_instances()
        self.populate_env_listeners()
        #self.populate_env_acls()

        self.vars = self.blueprint['vars']




    def _generate_resource(self, ResourceClass, spec, name=None, **kwargs):

        spec = {} if spec is None else spec
        if name is None:
            if 'name' not in spec:
                raise BlueprintLoaderError(f"No name to generate: {ResourceClass.__name__}, {str({**kwargs})}")
        else:
            spec['name'] = name

        resource = ResourceClass(self.env, spec, **kwargs)
        resource.prep_associations()
        resource.register()

        return resource

    def populate_env_hosts(self):

        host_groups = defaultdict(list)

        for host_name, host_spec in self.blueprint.blueprint['hosts'].items():
            host = self._generate_resource(Host, host_spec, name=host_name)

            for group_name in host.groups:
                host_groups[group_name].append(host)

        self.env.host_groups = {
            group_name: sorted(host_list)
            for group_name, host_list in host_groups.items()
        }

    def _generate_subnets(self, net):
        subnets = []
        for subnet_spec in net.get_subnets_data():
            subnet = self._generate_resource(Network,
                subnet_spec, parent_net=net
            )
            subnets.append(subnet)
            subnets.extend(self._generate_subnets(subnet))

        return subnets

    def populate_env_networks(self):

        # Generate WAN pseudo-network
        wan_net = self._generate_resource(Network,
            {'type': "wan", 'cidr': "0.0.0.0/0"}, name="wan"
        )

        # Create top level network objects and their subnets recursively
        for net_name, net_spec in self.blueprint.blueprint['networks'].items():
            net = self._generate_resource(Network, net_spec, name=net_name)
            self._generate_subnets(net)

    def populate_env_interfaces(self):
        """
        Creates Interface objects to connect a network and host

        """
        for host in self.env.hosts.values():
            host_ifaces_data = host.get_interfaces_data()

            for data in host_ifaces_data:
                self._generate_resource(Interface,
                    data[0], host=host, network=data[1]
                )


    def populate_env_services(self):

        for svc_name, svc_spec in self.blueprint.blueprint['services'].items():
            svc_spec['name'] = svc_name
            svc = self._generate_resource(Service,
                svc_spec, name=svc_name, defaults=self.blueprint.svc_defaults
            )


    def populate_env_service_instances(self):
        """
        Creates ServiceInstance objects to connect a service
        and host.

        Since some services may reference other services for
        the hosts it's meant to run on, loop over the services
        until everything is resolved, or it reaches max
        iterations. This is to avoid reference loops, where
        resolution can't be completed.

        """
        i = 0
        max_iterations = 10
        prev_populated_services_len = -1

        instances_data = []
        populated_services = []
        while (
            len(populated_services) < len(self.env.services)
            and len(populated_services) != prev_populated_services_len
            and i < max_iterations
        ):
            i = i + 1
            prev_populated_services_len = len(populated_services)

            for svc in self.env.services.values():
                if svc.hosts_complete:
                    continue

                data = svc.get_instances_data()
                if data is False:
                    continue

                service_instances = []
                for inst_data in data:
                    instance = self._generate_resource(ServiceInstance,
                        inst_data[0], service=svc, host=inst_data[1]
                    )
                    log.debug(f"Instance data: {json.dumps(instance.introspect, indent=4)}")

                populated_services.append(svc.name)

    def populate_env_listeners(self):
        """
        Creates Listener objects to connect a service instances to interfaces

        """
        for inst in self.env.service_instances.values():
            for iface in inst.interfaces.values():
                listener = self._generate_resource(Listener,
                    {'name': f"{iface.name}-{inst.name}"},
                    interface=iface, service_instance=inst
                )
                log.debug(f"Listener data: {json.dumps(listener.introspect, indent=4)}")


    def populate_env_acls(self):

        # Generate acls
        for resource in self.env.resources.values():
            resource.gen_acls()
