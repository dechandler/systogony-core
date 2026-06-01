"""


"""
class Constructor:

    def __init__(self, config, blueprint, env, EnvResourceClass):

        self.config = config
        self.blueprint = blueprint
        self.env = env
        self.EnvResourceClass = EnvResourceClass

        self.specs = {}

        self.regularize()
        self.populate()

    def regularize(self):

        pass

    def populate(self):

        # Create top level network objects and their subnets recursively
        for spec in self.specs.values():

            resource = self.EnvResourceClass(self.env, spec, **kwargs)
            resource.prep_associations()
            resource.register()
