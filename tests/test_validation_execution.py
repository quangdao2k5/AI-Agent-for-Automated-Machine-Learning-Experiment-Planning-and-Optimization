import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from scripts.validation_execution import target_reached,PatientClient


class ValidationExecutionTests(unittest.TestCase):
    def prompt(self,goal='target',target=.85):
        return 'fixed\nOptimization request (fixed before run):\n'+json.dumps({'goal':goal,'target':target})

    def test_only_stops_on_observed_requested_target_after_two_successes(self):
        good=lambda x:SimpleNamespace(status='success',mean_cv_macro_f1=x)
        self.assertFalse(target_reached(self.prompt(),[good(.9)]))
        self.assertFalse(target_reached(self.prompt(),[good(.8),good(.84)]))
        self.assertTrue(target_reached(self.prompt(),[good(.8),good(.85)]))
        self.assertFalse(target_reached(self.prompt('search'),[good(.9),good(.95)]))
        self.assertFalse(target_reached(self.prompt(),[good(.9),SimpleNamespace(status='error',mean_cv_macro_f1=None)]))

    def test_transport_change_does_not_enable_sdk_retries(self):
        from unittest.mock import MagicMock
        client=MagicMock()
        def init(obj,*args,**kwargs):obj._client=client
        with patch('scripts.validation_execution._client.__init__',init):
            obj=PatientClient({}, {}, None, None)
        client.with_options.assert_called_once_with(timeout=180.,max_retries=0)
        self.assertEqual(obj.request_timeout,180.)


if __name__=='__main__':unittest.main()
