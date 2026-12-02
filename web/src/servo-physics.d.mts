import type {ServoLoadState} from './protocol';
export interface ServoOptions {voltage?:number;strength?:number;kp?:number}
export interface BodyInertia {mass:number;center:number[];tensor:number[]}
export const SERVO_PROFILE: {
  schema:string;engine:string;status:string;nominalVoltage:number;stallTorque:number;
  noLoadSpeed:number;kp:number;jointDamping:number;temperaturePrediction:false;
  sources:Record<string,string>;
  blocked:{minimum_effort_fraction:number;minimum_error_deg:number;maximum_speed_deg_s:number};
};
export function servoEnvelope(options?:ServoOptions):{voltage:number;strength:number;referenceTorque:number;torqueLimit:number;noLoadSpeed:number};
export function servoActuatorXml(name:string,range:number[],options?:ServoOptions):string;
export function servoModelXml(xml:string,options?:ServoOptions):string;
export function principalTensor(diagonal:number[],quaternion:number[]):number[];
export function payloadInertia(base:BodyInertia,payload:number,position?:number[]):BodyInertia;
export function payloadXml(xml:string,base:BodyInertia,payload:number):string;
export class ServoTelemetry {
  constructor(count:number,limit:number);
  latest:ServoLoadState|null;
  update(torque:number[],errorRad:number[],speedRad:number[],dt:number):ServoLoadState;
}
