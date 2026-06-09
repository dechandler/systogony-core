"""


"""
class Constructor:

    def __init__(self, env, spec):

        self.env = env
        self.config = env.config

        self.spec = spec


    def regularize_vars(self, new_spec, old_spec):
        """
        # Filter and cordon extra vars
        # Vars explicitly declared under 'vars' win over implicit extra vars
        """
        new_spec['vars'].update({
            k: v for k, v in old_spec.items() if k not in new_spec
        })
        if 'vars' in new_spec['vars']:
            new_spec['vars'].update(new_spec['vars']['vars'])
            del new_spec['vars']['vars']
        new_spec['vars'] = {
            k: v for k, v in new_spec['vars'].items() if k not in new_spec
        }


    def regularize(self):

        for name, spec in self.spec.items():
            self.spec[name] = self.regularize_one(name, spec)

    def regularize_one(self, name, spec):
        """

        """
        resource_name = '.'.join([self.resource_type, name])

        regularized = {
            'name': name,
            'long_name': resource_name,
            'full_name': spec.get('full_name', name),
            'access': spec.get('access') or {},
            'allows': spec.get('allows') or {},
            'vars': {}
        }

        self.regularize_vars(regularized, spec)

        return regularized


    def populate(self):

        for spec in self.spec.values():
            self.populate_one(spec)

    def populate_one(self, spec, **kwargs):

        resource = self.EnvResourceClass(self.env, spec, **kwargs)
        resource.prep_associations()
        resource.register()

        return resource