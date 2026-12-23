"""Left/right tied network heads, with no action override or extra observation."""
import torch as th
import numpy as np
from stable_baselines3.common.policies import ActorCriticPolicy
from stable_baselines3.common.running_mean_std import RunningMeanStd
from torch import nn
PERM = (0,1,5,6,7,2,3,4,8,9,10,14,15,16,11,12,13)
ACT = (3,4,5,0,1,2)
class PooledStats(RunningMeanStd):
    def update(self,arr):
        # Same number of observations. Pool exchangeable coordinates.
        mean=arr.mean(0,dtype='float64')
        var=arr.var(0,dtype='float64')
        mirror=mean[list(PERM)]
        self.update_from_moments(.5*(mean+mirror),.5*(var+var[list(PERM)])+.25*(mean-mirror)**2,arr.shape[0])

class TwinTorso(nn.Module):
    def __init__(self):
        super().__init__()
        self.latent_dim_pi=self.latent_dim_vf=64
        self.policy_net=nn.Sequential(nn.Linear(17,64),nn.Tanh(),nn.Linear(64,64),nn.Tanh())
        self.value_net=nn.Sequential(nn.Linear(17,64),nn.Tanh(),nn.Linear(64,64),nn.Tanh())
    @staticmethod
    def inputs(x):
        return th.cat((x,x[...,PERM]),0)
    def forward_actor(self,x):
        return self.policy_net(self.inputs(x))
    def forward_critic(self,x):
        v,w=self.value_net(self.inputs(x)).chunk(2,0)
        return .5*(v+w)
    def forward(self,x):
        return self.forward_actor(x), self.forward_critic(x)
class TwinPolicy(ActorCriticPolicy):
    def _build_mlp_extractor(self):
        self.mlp_extractor=TwinTorso()
    def _get_action_dist_from_latent(self,latent_pi):
        direct,mirror=self.action_net(latent_pi).chunk(2,0)
        mu=.5*(direct+mirror[...,ACT])
        log_std=.5*(self.log_std+self.log_std[list(ACT)])
        return self.action_dist.proba_distribution(mu,log_std)
