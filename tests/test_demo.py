from demo import port_is_free, rehearse


def test_the_rehearsal_is_ready_with_no_network():
    result = rehearse()
    assert result.ready
    assert (result.wrong_auto, result.rerun_writes, result.missing_answers) == (0, 0, 0)
    assert result.model_automation > result.rules_automation
    assert result.matched + result.waiting == 34


def test_a_busy_port_is_noticed():
    import socket

    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        assert not port_is_free(taken.getsockname()[1])
