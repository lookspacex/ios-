#import "HoldputfindModel.h"

@implementation HoldputfindModel

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary {
    return [[self alloc] initWithDictionary:dictionary];
}

- (instancetype)initWithDictionary:(NSDictionary *)dictionary {
    self = [super init];
    if (self) {
    id value_makeputcome = dictionary[@"makeputcome"];
    if ([value_makeputcome isKindOfClass:[NSArray class]]) { self.makeputcome = value_makeputcome; }
    id value_awayaparttake = dictionary[@"awayaparttake"];
    if ([value_awayaparttake isKindOfClass:[NSString class]]) { self.awayaparttake = value_awayaparttake; }
    else if ([value_awayaparttake respondsToSelector:@selector(stringValue)]) { self.awayaparttake = [value_awayaparttake stringValue]; }
    id value_putonmake = dictionary[@"putonmake"];
    if ([value_putonmake isKindOfClass:[NSString class]]) { self.putonmake = value_putonmake; }
    else if ([value_putonmake respondsToSelector:@selector(stringValue)]) { self.putonmake = [value_putonmake stringValue]; }
    id value_lookholdinto = dictionary[@"lookholdinto"];
    if ([value_lookholdinto respondsToSelector:@selector(boolValue)]) { self.lookholdinto = [value_lookholdinto boolValue]; }
    id value_awayintobring = dictionary[@"awayintobring"];
    if ([value_awayintobring respondsToSelector:@selector(boolValue)]) { self.awayintobring = [value_awayintobring boolValue]; }
    }
    return self;
}

@end
