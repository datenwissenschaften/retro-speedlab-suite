Feature: The policy trains on the CPU
  As the owner of RetroSpeedLab
  I want the PPO policy to train without an NVIDIA GPU
  So that the runner can move to a server that has none

  The policy is a small network of 2048 RAM bytes and two layers of 256. On the GPU server under the rotation's load,
  a round on the CPU with one torch thread took about 12 % longer than on the GPU and almost no more CPU time, while
  torch's default of one thread per core competed with the emulators and doubled it.

  Scenario: No GPU in the machine
    Given a machine whose torch sees no GPU
    When the policy starts training
    Then it trains on the CPU with one torch thread
