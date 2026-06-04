import inspect
import unittest
from typing import Protocol

from core.ports.repositories import Repository, UnitOfWork


class RepositoryPortContractsTests(unittest.TestCase):
    def test_ports_are_importable(self):
        self.assertTrue(UnitOfWork)
        self.assertTrue(Repository)

    def test_ports_are_protocols(self):
        for protocol in [UnitOfWork, Repository]:
            with self.subTest(protocol=protocol.__name__):
                self.assertTrue(issubclass(protocol, Protocol))

    def test_unit_of_work_exposes_expected_methods(self):
        self.assertTrue(hasattr(UnitOfWork, "__enter__"))
        self.assertTrue(hasattr(UnitOfWork, "__exit__"))
        self.assertTrue(hasattr(UnitOfWork, "commit"))
        self.assertTrue(hasattr(UnitOfWork, "rollback"))

    def test_repository_exposes_expected_methods(self):
        self.assertTrue(hasattr(Repository, "add"))
        self.assertTrue(hasattr(Repository, "get"))
        self.assertTrue(hasattr(Repository, "list"))

    def test_unit_of_work_method_signatures(self):
        enter = inspect.signature(UnitOfWork.__enter__)
        exit_ = inspect.signature(UnitOfWork.__exit__)
        commit = inspect.signature(UnitOfWork.commit)
        rollback = inspect.signature(UnitOfWork.rollback)

        self.assertEqual(list(enter.parameters), ["self"])
        self.assertEqual(enter.return_annotation, object)

        self.assertEqual(list(exit_.parameters), ["self", "exc_type", "exc", "tb"])
        self.assertEqual(exit_.return_annotation, None)

        self.assertEqual(list(commit.parameters), ["self"])
        self.assertEqual(commit.return_annotation, None)

        self.assertEqual(list(rollback.parameters), ["self"])
        self.assertEqual(rollback.return_annotation, None)

    def test_repository_method_signatures(self):
        add = inspect.signature(Repository.add)
        get = inspect.signature(Repository.get)
        list_ = inspect.signature(Repository.list)

        self.assertEqual(list(add.parameters), ["self", "record"])
        self.assertEqual(add.return_annotation, object)

        self.assertEqual(list(get.parameters), ["self", "record_id"])
        self.assertEqual(get.return_annotation, object | None)

        self.assertEqual(list(list_.parameters), ["self", "filters"])
        self.assertIsNone(list_.parameters["filters"].default)
        self.assertEqual(list_.return_annotation, list[object])

    def test_no_implementation_classes_are_added(self):
        import core.ports.repositories as repository_ports

        public_classes = {
            name
            for name, value in vars(repository_ports).items()
            if inspect.isclass(value)
            and not name.startswith("_")
            and value.__module__ == repository_ports.__name__
        }

        self.assertEqual(public_classes, {"UnitOfWork", "Repository"})


if __name__ == "__main__":
    unittest.main()
