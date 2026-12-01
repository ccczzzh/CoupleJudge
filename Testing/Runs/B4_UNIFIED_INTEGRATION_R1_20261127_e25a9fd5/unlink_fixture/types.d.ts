declare const process:{env:Record<string,string|undefined>}
declare module '*.png' { const value:string;export default value }
declare module '*.scss'
declare module 'react' {
 export type PropsWithChildren<P> = P & {children?:any}
 export type ComponentType<P> = (props:P)=>any
 export function useState<T>(value:T):[T,(value:T|((old:T)=>T))=>void]
 export function useRef<T>(value:T):{current:T}
 export function useEffect(fn:()=>void|(()=>void),deps:unknown[]):void
 export function useLayoutEffect(fn:()=>void|(()=>void),deps:unknown[]):void
}
declare module 'react/jsx-runtime' {export const jsx:any;export const jsxs:any;export const Fragment:any}
declare namespace JSX { interface IntrinsicAttributes {key?:string|number} interface IntrinsicElements {[key:string]:any} }
declare module '@tarojs/components' {export const View:any,Text:any,Button:any,Input:any,Textarea:any,Image:any}
declare module '@tarojs/taro' {
 const Taro: {
 getStorageSync(key:string):unknown;setStorageSync(key:string,value:unknown):void;removeStorageSync(key:string):void;
 login():Promise<{code:string}>;request<T>(o:{url:string;method:string;header?:Record<string,string>;data?:unknown}):Promise<{statusCode:number;data:T;header:Record<string,unknown>}>;
 showModal(o:{title:string;content?:string;showCancel?:boolean;confirmText?:string;cancelText?:string;confirmColor?:string;cancelColor?:string}):Promise<{confirm:boolean;cancel:boolean}>;
 showToast(o:{title:string;icon?:string;duration?:number}):Promise<unknown>;
 navigateTo(o:{url:string}):Promise<unknown>;switchTab(o:{url:string}):Promise<unknown>;navigateBack(o:{delta:number}):Promise<unknown>;setClipboardData(o:{data:string}):Promise<unknown>;
 getEnv():string;ENV_TYPE:{WEAPP:string}
 };export default Taro;
 export function useDidShow(fn:()=>void):void;export function useDidHide(fn:()=>void):void;export function useLaunch(fn:()=>void):void;export function useRouter():{params:Record<string,string|undefined>};
}
