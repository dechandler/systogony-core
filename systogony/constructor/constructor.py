"""


"""
class Constructor:

    def __init__(self, env, spec):

        self.env = env
        self.config = env.config

        self.spec = spec

        self.regularize()
        self.populate()


    def regularize(self):

        for name, spec in self.spec.items():
            self.spec[name] = self.regularize_one(name, spec)

    def regularize_one(self, name, spec):
        """

        """
        regularized = {
            'name': name,
            'long_name': '.'.join([self.resource_type, name]),
            'access': spec.get('access') or {},
            'allows': spec.get('allows') or {},
            'vars': {}
        }

        # Filter and cordon extra vars
        # Vars explicitly declared under 'vars' win over implicit extra vars
        regularized['vars'].update({
            k: v for k, v in spec.items() if k not in regularized
        })
        regularized['vars'].update(spec.get('vars', {}))

        return regularized


    def populate(self):

        for spec in self.spec.values():
            self.populate_one(spec)

    def populate_one(self, spec, **kwargs):

        resource = self.EnvResourceClass(self.env, spec, **kwargs)
        resource.prep_associations()
        resource.register()

        return resource